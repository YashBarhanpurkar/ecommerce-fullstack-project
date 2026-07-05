import sqlite3

from flask import Blueprint, jsonify, redirect, render_template, request, session, url_for

from ..db import get_db_cursor

cart_bp = Blueprint("cart", __name__)


def _is_ajax_request():
    """True when the request was made via fetch()/XHR rather than a normal form post."""
    return request.headers.get("X-Requested-With") == "XMLHttpRequest"


@cart_bp.route("/addToCart/<int:product_id>", methods=["POST"])
def addToCart(product_id):
    """
    Route handler to add an item to the user's cart.

    Args:
        product_id (int): The ID of the product to be added to the cart.

    Returns:
        Response: Redirects to the user home page after adding the item to the cart.
                  If called via fetch()/XHR (see _is_ajax_request), returns a small JSON
                  acknowledgement instead of a redirect so the caller isn't forced to
                  download and discard a full HTML page just to confirm success.
                  If the user is not logged in, redirects to the login page.
                  If there is an error adding the item to the cart, renders an error page.
    """
    if "userid" in session:
        userid = session["userid"]
        try:
            with get_db_cursor() as (sqliteConnection, cursor):
                # Fetching price of the selected product
                cursor.execute("SELECT ProductPrice FROM Products WHERE ProductID = ?", (product_id,))
                item_price = cursor.fetchone()[0]

                # Check if the product is already in the user's cart
                cursor.execute("SELECT Quantity FROM Cart WHERE UserID = ? AND ProductID = ?", (userid, product_id))
                cart_item = cursor.fetchone()
                if cart_item:
                    # If the product is already in the cart, increase the quantity
                    new_quantity = cart_item[0] + 1
                    cursor.execute(
                        "UPDATE Cart SET Quantity = ?, Amount = ? WHERE UserID = ? AND ProductID = ?",
                        (new_quantity, item_price, userid, product_id),
                    )
                else:
                    # If the product is not in the cart, add it with quantity 1
                    quantity = 1
                    cursor.execute(
                        "INSERT INTO Cart (UserID, ProductID, Quantity, Amount) VALUES (?, ?, ?, ?)",
                        (userid, product_id, quantity, item_price),
                    )
                sqliteConnection.commit()

            if _is_ajax_request():
                return jsonify(success=True, product_id=product_id)
            return redirect(url_for("customer.customerConsole"))

        except sqlite3.Error as error:
            print("Error adding item to cart:", error)
            if _is_ajax_request():
                return jsonify(success=False, error=str(error)), 500
            return render_template("error.html", message="Error adding item to cart. Please try again later.")
    else:
        if _is_ajax_request():
            return jsonify(success=False, error="Not logged in"), 401
        return redirect(url_for("auth.login"))


@cart_bp.route("/userCart")
def userCart():
    """
    Route handler to render the user's cart page.

    Returns:
        Response: Renders the user's cart page with cart items and user's address.
                  If the user is not logged in, redirects to the login page.
                  If there is an error fetching cart items, renders an error page.
    """
    if "userid" in session:
        userid = session["userid"]
        try:
            with get_db_cursor() as (sqliteConnection, cursor):
                # Fetching all the products added by the user in the cart
                cursor.execute(
                    "SELECT Products.ProductID, Products.ProductName, Products.ProductPrice, Cart.Quantity, "
                    "Products.ProductImage FROM Cart JOIN Products ON Cart.ProductID = Products.ProductID "
                    "WHERE Cart.UserID = ?",
                    (userid,),
                )
                cart_items = cursor.fetchall()

                # Retrieve user's address
                cursor.execute("SELECT Address FROM CustomerData WHERE CustomerID = ?", (userid,))
                addressTuple = cursor.fetchone()
                user_address = addressTuple[0]

            return render_template("userCart.html", cart_items=cart_items, user_address=user_address)

        except sqlite3.Error as error:
            print("Error fetching cart items:", error)
            return render_template("error.html", message="Error fetching cart items. Please try again later.")

    else:
        return redirect("/login")


@cart_bp.route("/updateQuantity/<int:product_id>", methods=["POST"])
def updateQuantity(product_id):
    """
    Route handler to update the quantity of a product in the user's cart.

    Args:
        product_id (int): The ID of the product to update quantity for.

    Returns:
        Response: Redirects to the user's cart page after updating the quantity.
                  If the user is not logged in, redirects to the login page.
                  If there is an error updating the quantity, renders an error page.
    """
    if "userid" in session:
        userid = session["userid"]
        new_quantity = request.form.get("quantity")
        try:
            with get_db_cursor() as (sqliteConnection, cursor):
                # Update the quantity in the cart
                cursor.execute(
                    "UPDATE Cart SET Quantity = ? WHERE UserID = ? AND ProductID = ?",
                    (new_quantity, userid, product_id),
                )
                sqliteConnection.commit()
            return redirect("/userCart")

        except sqlite3.Error as error:
            print("Error updating quantity:", error)
            return render_template("error.html", message="Error updating quantity. Please try again later.")

    else:
        return redirect("/login")


@cart_bp.route("/removeFromCart/<int:product_id>", methods=["POST"])
def removeFromCart(product_id):
    """
    Route handler to remove an item from the user's cart.

    Args:
        product_id (int): The ID of the product to remove from the cart.

    Returns:
        Response: Redirects to the user's cart page after removing the item.
                  If the user is not logged in, redirects to the login page.
                  If there is an error removing the item, renders an error page.
    """
    if "userid" in session:
        userid = session["userid"]
        try:
            with get_db_cursor() as (sqliteConnection, cursor):
                # Remove the item from the cart
                cursor.execute("DELETE FROM Cart WHERE UserID = ? AND ProductID = ?", (userid, product_id))
                sqliteConnection.commit()
            return redirect("/userCart")

        except sqlite3.Error as error:
            print("Error removing item from cart:", error)
            return render_template("error.html", message="Error removing item from cart. Please try again later.")

    else:
        return redirect("/login")
