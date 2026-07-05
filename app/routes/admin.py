import datetime as dt
import random
import sqlite3

from flask import Blueprint, flash, make_response, redirect, render_template, request, session, url_for

from ..db import get_db_cursor

admin_bp = Blueprint("admin", __name__)

# Column order matches the CREATE TABLE statements in database/init_db.py.
# Keeping the SELECT list explicit (instead of SELECT *) means the row
# tuples handed to templates stay in this order even if the table's
# physical column order ever changes.
PRODUCT_COLUMNS = "ProductID, ProductName, ProductPrice, ProductDescription, ProductCategory, ProductImage"
CUSTOMER_COLUMNS = "CustomerID, CustomerName, Email, Password, ConfirmPassword, Address"
ORDER_COLUMNS = (
    "OrderID, OrderName, CustomerID, ProductID, Amount, Quantity, OrderStatus, "
    "Address, OrderedDate, ArrivingDate, DeliveredDate, CancelledDate, ReturnedDate, Feedback"
)


@admin_bp.route("/adminHome")
def adminConsole():
    """
    Renders the admin home page if the admin is logged in, otherwise redirects to the login page.

    Returns:
        str: Rendered admin home page template or redirects to login page.
    """
    if "adminId" in session:
        return render_template("adminHome.html")
    else:
        return redirect("/login")


@admin_bp.route("/addProduct")
def addProduct():
    """
    Renders the add product page.

    Returns:
        str: Rendered add product page template.
    """
    return render_template("addProduct.html")


@admin_bp.route("/addProductProcess", methods=["POST"])
def addProductProcess():
    """
    Processes the addition of a product to the database.

    Returns:
        str: Response with acknowledgment message if product is added successfully.
    """
    if request.method == "POST":
        # Catching the details of the orders added to the cart
        productName = request.form["productName"]
        productPrice = request.form["productPrice"]
        productCategory = request.form["productCategory"]
        productDescription = request.form["productDescription"]
        productImage = request.form["productImage"]

        # Generate a 3-digit random product ID that doesn't already exist in the database
        while True:
            with get_db_cursor() as (sqliteConnection, cursor):
                productId = random.randint(100, 999)
                cursor.execute("SELECT ProductID FROM Products WHERE ProductID = ?", (productId,))
                existing_product = cursor.fetchone()
            if not existing_product:
                break

        # Insert the product into the database
        with get_db_cursor() as (sqliteConnection, cursor):
            cursor.execute(
                """INSERT INTO Products
                              (ProductID, ProductName, ProductPrice, ProductCategory, ProductDescription, ProductImage)
                              VALUES (?, ?, ?, ?, ?, ?)""",
                (productId, productName, productPrice, productCategory, productDescription, productImage),
            )
            sqliteConnection.commit()

        # Acknowledgment message for product added successfully
        acknowledgment_message = (
            f"Product Added Successfully.\nProduct ID: {productId}\nProduct Name: {productName}\n"
            f"Product Price: {productPrice}"
        )

        # Return acknowledgment message as response
        response = make_response(acknowledgment_message, 200)
        return response


@admin_bp.route("/viewAllProducts")
def viewAllProducts():
    """
    Renders the view all products page.

    Returns:
        str: Rendered view all products page template.
    """
    try:
        with get_db_cursor() as (sqliteConnection, cursor):
            # Fetching all the products from the database
            cursor.execute(f"SELECT {PRODUCT_COLUMNS} FROM Products")
            products = cursor.fetchall()
        return render_template("viewAllProducts.html", products=products)
    except sqlite3.Error as error:
        print("Error fetching products:", error)
        return render_template("error.html", message="Error fetching products. Please try again later.")


@admin_bp.route("/updateProduct", methods=["POST"])
def updateProduct():
    """
    Updates product information in the database.

    Returns:
        str: Redirects back to viewAllProducts page.
    """
    if request.method == "POST":
        # Catching the details from the update product form
        productId = request.form["productId"]
        productName = request.form["productName"]
        productPrice = request.form["productPrice"]
        productCategory = request.form["productCategory"]
        productDescription = request.form["productDescription"]

        # Update product in the database
        with get_db_cursor() as (conn, cursor):
            cursor.execute(
                "UPDATE Products SET ProductName = ?, ProductPrice = ?, ProductCategory = ?, ProductDescription = ? "
                "WHERE ProductID = ?",
                (productName, productPrice, productCategory, productDescription, productId),
            )
            conn.commit()

        # Redirect back to the viewAllProducts page
        return redirect(url_for("admin.viewAllProducts"))


@admin_bp.route("/deleteProduct/<int:product_id>", methods=["POST", "DELETE"])
def deleteProduct(product_id):
    """
    Deletes a product from the database.

    Args:
        product_id (int): The ID of the product to be deleted.

    Returns:
        str: Redirects back to viewAllProducts page.
    """
    if request.method == "DELETE" or request.method == "POST":
        # Delete product from the database whose id is paased
        with get_db_cursor() as (sqliteConnection, cursor):
            cursor.execute("DELETE FROM Products WHERE ProductID = ?", (product_id,))
            sqliteConnection.commit()
        # Redirect back to the viewAllProducts page
        return redirect(url_for("admin.viewAllProducts"))


# Rendering view all customers page
@admin_bp.route("/viewCustomers")
def viewCustomers():
    """
    Renders the view all customers page.

    Returns:
        str: Rendered view all customers page template.
    """
    if "adminId" in session:
        try:
            with get_db_cursor() as (sqliteConnection, cursor):
                # Fetching all the customers from the Datbase
                cursor.execute(f"SELECT {CUSTOMER_COLUMNS} FROM CustomerData")
                customers = cursor.fetchall()
            return render_template("viewCustomers.html", customers=customers)
        except sqlite3.Error as error:
            print("Error fetching customer data:", error)
            return render_template("error.html", message="Error fetching customer data. Please try again later.")


@admin_bp.route("/viewAllOrders")
def viewAllOrders():
    """
    Renders the view all orders page.

    Returns:
        str: Rendered view all orders page template.
    """
    if "adminId" in session:
        try:
            with get_db_cursor() as (sqliteConnection, cursor):
                # Fetch every order once and bucket by status in Python instead of
                # running one query per status.
                cursor.execute(f"SELECT {ORDER_COLUMNS} FROM OrderDetails")
                all_orders = cursor.fetchall()

            orders_by_status = {
                "Confirmed": [],
                "In Transit": [],
                "Delivered": [],
                "Cancelled": [],
                "Returned": [],
            }
            for order in all_orders:
                orders_by_status.setdefault(order[6], []).append(order)

            return render_template(
                "viewAllOrders.html",
                confirmed_orders=orders_by_status["Confirmed"],
                in_transit_orders=orders_by_status["In Transit"],
                delivered_orders=orders_by_status["Delivered"],
                cancelled_orders=orders_by_status["Cancelled"],
                returned_orders=orders_by_status["Returned"],
            )
        except sqlite3.Error as error:
            print("Error fetching orders:", error)
            return render_template("error.html", message="Error fetching orders. Please try again later.")
    else:
        return redirect("/login")


@admin_bp.route("/orderToInTransit/<int:productID>/<int:orderID>", methods=["POST"])
def orderToInTransit(productID, orderID):
    """
    Route handler to update the order status from confirmed to in-transit.

    Args:
        productID (int): The ID of the product in the order.
        orderID (int): The ID of the order.

    Returns:
        Response: Redirects to the viewAllOrders route upon successful update.
    """
    if "adminId" in session:
        try:
            with get_db_cursor() as (sqliteConnection, cursor):
                # Updating the order status
                cursor.execute(
                    "UPDATE OrderDetails SET OrderStatus = 'In Transit' WHERE OrderID = ? AND ProductID = ?",
                    (orderID, productID),
                )
                sqliteConnection.commit()
        except sqlite3.Error as error:
            print("Error cancelling order:", error)
            flash("Error cancelling order. Please try again later.", "error")
        return redirect(url_for("admin.viewAllOrders"))
    else:
        return redirect("/login")


@admin_bp.route("/orderToDelivered/<int:productID>/<int:orderID>", methods=["POST"])
def orderToDelivered(productID, orderID):
    """
    Route handler to update the order status from in-transit to delivered.

    Args:
        productID (int): The ID of the product in the order.
        orderID (int): The ID of the order.

    Returns:
        Response: Redirects to the viewAllOrders route upon successful update.
    """
    if "adminId" in session:
        try:
            # The delivered date here would be the date on which the update button would be clcicked
            deliveredDate = dt.datetime.now().strftime("%d/%m/%Y")

            with get_db_cursor() as (sqliteConnection, cursor):
                # Updating the order status
                cursor.execute(
                    "UPDATE OrderDetails SET OrderStatus = 'Delivered', DeliveredDate = ? "
                    "WHERE OrderID = ? AND ProductID = ?",
                    (deliveredDate, orderID, productID),
                )
                sqliteConnection.commit()
        except sqlite3.Error as error:
            print("Error cancelling order:", error)
            flash("Error cancelling order. Please try again later.", "error")
        return redirect(url_for("admin.viewAllOrders"))
    else:
        return redirect("/login")
