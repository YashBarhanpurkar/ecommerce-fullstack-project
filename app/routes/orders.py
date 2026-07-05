import datetime as dt
import random
import sqlite3

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from ..db import get_db_cursor

orders_bp = Blueprint("orders", __name__)


@orders_bp.route("/paymentPage", methods=["GET", "POST"])
def paymentPage():
    """
    Route handler for displaying the payment page.

    Returns:
        Response: Renders the payment page with cart items and total price.
                  If the user is not logged in, redirects to the login page.
                  If there is an error fetching cart items, renders an error page.
    """
    if "userid" in session:
        userid = session["userid"]
        try:
            with get_db_cursor() as (sqliteConnection, cursor):
                # Retrieve user's cart items
                cursor.execute(
                    "SELECT Products.ProductName, Products.ProductPrice, Cart.Quantity, Products.ProductImage "
                    "FROM Cart JOIN Products ON Cart.ProductID = Products.ProductID WHERE Cart.UserID = ?",
                    (userid,),
                )
                cart_items = cursor.fetchall()

            # Calculate total price
            total_price = sum(item[1] * item[2] for item in cart_items)

            # Displaying all the items and total price of all the items in the cart
            return render_template("paymentPage.html", cart_items=cart_items, total_price=total_price)

        except sqlite3.Error as error:
            print("Error fetching cart items for payment page:", error)
            return render_template(
                "error.html", message="Error fetching cart items for payment page. Please try again later."
            )

    else:
        return redirect("/login")


@orders_bp.route("/processPayment", methods=["POST"])
def processPayment():
    """
    Route handler for processing payments.

    Returns:
        Response: Redirects to the payment success page with order details upon successful payment.
                  If there's an error processing payment, flashes an error message and renders the payment page again.
                  If the user is not logged in, redirects to the login page.
    """
    if request.method == "POST":
        if "userid" in session:
            userid = session["userid"]
            try:
                with get_db_cursor() as (sqliteConnection, cursor):
                    # Fetching address of the customer from the database
                    cursor.execute("SELECT Address FROM CustomerData WHERE CustomerID=?", (userid,))
                    address = cursor.fetchone()[0]

                    # Fetching the product ids of the products added by the user in the cart
                    cursor.execute("SELECT ProductID FROM Cart Where UserID = ?", (userid,))
                    products = cursor.fetchall()
                    product_ids = [row[0] for row in products]

                    # Generating a random 7 digit order id, that is not already present
                    while True:
                        orderId = random.randint(1000000, 9999999)
                        cursor.execute("SELECT OrderID FROM OrderDetails WHERE OrderID = ?", (orderId,))
                        existing_order = cursor.fetchone()
                        if not existing_order:
                            break

                    # Setting the ordered date as the date when the payment was done
                    orderedDate = dt.datetime.now().strftime("%d/%m/%Y")

                    # Calculate the arriving date (7 days after ordered date)
                    ordered_datetime = dt.datetime.strptime(orderedDate, "%d/%m/%Y")
                    arriving_datetime = ordered_datetime + dt.timedelta(days=7)
                    arriving_date = arriving_datetime.strftime("%d/%m/%Y")

                    for product_id in product_ids:
                        # Calculate total amount
                        total_amount = 0

                        cursor.execute("SELECT ProductName FROM Products WHERE ProductID = ?", (product_id,))
                        orderName = cursor.fetchone()[0]

                        cursor.execute(
                            "SELECT Quantity, Amount FROM Cart WHERE ProductID = ? AND UserID = ?",
                            (product_id, userid),
                        )
                        data = cursor.fetchall()

                        for row in data:
                            product_price = row[1]
                            product_quantity = row[0]
                            total_amount += product_price * product_quantity

                        total_amount = round(total_amount, 2)

                        # Setting the order staus to confirmed
                        order_status = "Confirmed"

                        # Insert order details into the database for each product
                        cursor.execute(
                            """INSERT INTO OrderDetails
                                        (OrderID, OrderName, CustomerID, ProductID, Amount, Quantity, OrderStatus, Address, OrderedDate, ArrivingDate)
                                        VALUES (?,?,?,?,?,?,?,?,?,?)""",
                            (
                                orderId,
                                orderName,
                                userid,
                                product_id,
                                total_amount,
                                product_quantity,
                                order_status,
                                address,
                                orderedDate,
                                arriving_date,
                            ),
                        )
                        sqliteConnection.commit()
                return redirect(url_for("orders.paymentSuccess", orderId=orderId, productIds=product_ids))

            except sqlite3.Error as error:
                print("Error processing payment:", error)
                flash("Error processing payment. Please try again later.", "error")
                return render_template("paymentPage.html")

        else:
            return redirect("/login")


@orders_bp.route("/paymentSuccess")
def paymentSuccess():
    """
    Route handler for displaying payment success page.

    Returns:
        Response: Renders the payment success page with order details upon successful payment.
                  If there's an error fetching order details, renders an error page.
                  If the user is not logged in, redirects to the login page.
    """
    # Check if user is logged in
    if "userid" in session:
        userid = session["userid"]
        orderId = request.args.get("orderId")

        try:
            with get_db_cursor() as (sqliteConnection, cursor):
                # Fetch order details based on order ID and product IDs
                cursor.execute("SELECT ProductID FROM OrderDetails WHERE OrderID = ? ", (orderId,))
                productIds = cursor.fetchall()

                order_details = []
                for productId in productIds:
                    # Fetch product name, quantity, and amount for each product in the order
                    cursor.execute(
                        "SELECT ProductName, Quantity, Amount FROM OrderDetails JOIN Products "
                        "ON OrderDetails.ProductID = Products.ProductID WHERE OrderID = ? AND OrderDetails.ProductID = ?",
                        (orderId, productId[0]),
                    )
                    order_detail = cursor.fetchone()
                    order_details.append(order_detail)

                # Clear the user's cart after successful payment
                cursor.execute("DELETE FROM Cart WHERE UserID = ?", (userid,))
                sqliteConnection.commit()

        except sqlite3.Error as error:
            # Handle database errors
            print("Error fetching order details:", error)
            return render_template("error.html", message="Error fetching order details. Please try again later.")

        # Render payment success page with order details
        return render_template("paymentSuccess.html", orderId=orderId, orderDetails=order_details)


@orders_bp.route("/userOrders")
def userOrders():
    """
    Route handler for displaying user orders.

    Returns:
        Response: Renders the user orders page with confirmed, in transit, delivered, and cancelled orders.
                  If there's an error fetching user orders, renders an error page.
                  If the user is not logged in, redirects to the login page.
    """
    if "userid" in session:
        userid = session["userid"]
        try:
            with get_db_cursor() as (sqliteConnection, cursor):
                # Fetch every order for this customer once and bucket by status in Python
                # instead of running one query per status.
                cursor.execute("SELECT * FROM OrderDetails WHERE CustomerID = ?", (userid,))
                all_orders = cursor.fetchall()

            orders_by_status = {
                "Confirmed": [],
                "In Transit": [],
                "Delivered": [],
                "Cancelled": [],
            }
            for order in all_orders:
                orders_by_status.setdefault(order[6], []).append(order)

            return render_template(
                "userOrders.html",
                username=session["username"],
                confirmed_orders=orders_by_status["Confirmed"],
                in_transit_orders=orders_by_status["In Transit"],
                delivered_orders=orders_by_status["Delivered"],
                cancelled_orders=orders_by_status["Cancelled"],
            )
        except sqlite3.Error as error:
            print("Error fetching user orders:", error)
            return render_template("error.html", message="Error fetching user orders. Please try again later.")
    else:
        return redirect("/login")


@orders_bp.route("/submitFeedback/<int:order_id>/<int:product_id>", methods=["POST"])
def submitFeedback(order_id, product_id):
    """
    Route handler for submitting feedback on a product from a specific order.

    Args:
        order_id (int): The ID of the order.
        product_id (int): The ID of the product for which feedback is being submitted.

    Returns:
        Response: Redirects the user to the userOrders page after successfully submitting feedback.
                  If there's an error submitting feedback or the user is not logged in, redirects to the login page.
    """
    # Check if user is logged in
    if "userid" in session:
        # Get feedback from form data
        feedback = request.form.get("feedback")
        try:
            with get_db_cursor() as (sqliteConnection, cursor):
                # Update the feedback for the specific order and product in the database
                cursor.execute(
                    "UPDATE OrderDetails SET Feedback = ? WHERE OrderID = ? AND ProductID = ?",
                    (feedback, order_id, product_id),
                )
                sqliteConnection.commit()
            # Redirect user to the userOrders page after successfully submitting feedback
            return redirect(url_for("orders.userOrders"))
        except sqlite3.Error as error:
            # Handle database errors
            print("Error fetching user orders:", error)
            return render_template("error.html", message="Error fetching user orders. Please try again later.")
    else:
        return redirect("/login")


@orders_bp.route("/updateOrderAddress/<int:productID>/<int:orderID>", methods=["POST"])
def updateOrderAddress(productID, orderID):
    """
    Route handler for updating the delivery address of an order.

    Args:
        productID (int): The ID of the product associated with the order.
        orderID (int): The ID of the order to update.

    Returns:
        Response: Redirects the user to the userOrders page after successfully updating the address.
                  If there's an error updating the address or the user is not logged in, redirects to the login page.
    """
    # Check if the user is logged in
    if "userid" in session:
        # Get the new address from the form data
        newAddress = request.form.get("newAddress")

        try:
            with get_db_cursor() as (sqliteConnection, cursor):
                # Update the order address in the database
                cursor.execute(
                    "UPDATE OrderDetails SET Address = ? WHERE OrderID = ? AND ProductID = ?",
                    (newAddress, orderID, productID),
                )
                # Commit the transaction
                sqliteConnection.commit()

        except sqlite3.Error as error:
            # Handle any errors that occur during the database operation
            print("Error updating address:", error)
            # Flash an error message to the user
            flash("Error updating address. Please try again later.", "error")

        # Redirect the user to the userOrders page after updating the address
        return redirect(url_for("orders.userOrders"))
    else:
        # Redirect the user to the login page if they are not logged in
        return redirect("/login")


@orders_bp.route("/cancelOrder/<int:productID>/<int:orderID>", methods=["POST"])
def cancelOrder(productID, orderID):
    """
    Route handler for cancelling an order.

    Args:
        productID (int): The ID of the product associated with the order.
        orderID (int): The ID of the order to cancel.

    Returns:
        Response: Redirects the user to the userOrders page after successfully cancelling the order.
                  If there's an error cancelling the order or the user is not logged in, redirects to the login page.
    """
    # Check if user is logged in
    if "userid" in session:
        try:
            # Get current date for cancellation
            cancelledDate = dt.datetime.now().strftime("%d/%m/%Y")

            with get_db_cursor() as (sqliteConnection, cursor):
                # Update the order status to 'Cancelled' and set the cancelled date
                cursor.execute(
                    "UPDATE OrderDetails SET OrderStatus = 'Cancelled', CancelledDate = ?, ArrivingDate = '' "
                    "WHERE OrderID = ? AND ProductID = ?",
                    (cancelledDate, orderID, productID),
                )
                # Commit the transaction
                sqliteConnection.commit()
        except sqlite3.Error as error:
            # Handle any database errors
            print("Error cancelling order:", error)
            flash("Error cancelling order. Please try again later.", "error")

        # Redirect user to the userOrders route upon successful cancellation
        return redirect(url_for("orders.userOrders"))
    else:
        # Redirect user to the login page if not logged in
        return redirect("/login")


@orders_bp.route("/returnOrder/<int:productID>/<int:orderID>", methods=["POST"])
def returnOrder(productID, orderID):
    """
    Route handler for returning an order.

    Args:
        productID (int): The ID of the product associated with the order.
        orderID (int): The ID of the order to return.

    Returns:
        Response: Redirects the user to the userOrders page after successfully returning the order.
                  If there's an error returning the order or the user is not logged in, redirects to the login page.
    """
    # Check if the user is logged in
    if "userid" in session:
        try:
            # Get the current date and time
            returnedDate = dt.datetime.now().strftime("%d/%m/%Y")

            with get_db_cursor() as (sqliteConnection, cursor):
                # Update the order status to 'Returned' and set the returned date
                cursor.execute(
                    "UPDATE OrderDetails SET OrderStatus = 'Returned', ReturnedDate = ? WHERE OrderID = ? AND ProductID = ?",
                    (returnedDate, orderID, productID),
                )
                # Commit the transaction
                sqliteConnection.commit()
        except sqlite3.Error as error:
            # Handle any errors that occur during the database operation
            print("Error cancelling order:", error)
            flash("Error cancelling order. Please try again later.", "error")

        # Redirect the user to the userOrders route after processing the request
        return redirect(url_for("orders.userOrders"))
    else:
        # Redirect the user to the login page if not logged in
        return redirect("/login")
