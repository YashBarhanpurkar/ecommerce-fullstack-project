import sqlite3

from flask import Blueprint, flash, redirect, render_template, request, session

from ..db import get_db_cursor

customer_bp = Blueprint("customer", __name__)

# Keep this in sync with the CREATE TABLE order in database/init_db.py.
PRODUCT_COLUMNS = "ProductID, ProductName, ProductPrice, ProductDescription, ProductCategory, ProductImage"


def fetch_customer_data(userID):
    """
    Fetches customer data for a given userID from the SQLite database.

    Args:
        userID (int): The ID of the customer whose data is to be fetched.

    Returns:
        tuple or None: A tuple containing customer data (CustomerName, CustomerID, Email, Password) if found, or None if no data is found or an error occurs.
    """
    try:
        with get_db_cursor() as (sqliteConnection, cursor):
            # Execute the SQL query to fetch customer data for the specified userID
            cursor.execute(
                "SELECT CustomerName, CustomerID, Email, Password FROM CustomerData WHERE CustomerID = ?", (userID,)
            )
            # Fetch the first row of the result set
            return cursor.fetchone()
    except sqlite3.Error as error:
        # Print an error message if an SQLite error occurs
        print("Error fetching customer data:", error)
        return None


@customer_bp.route("/userHome")
def customerConsole():
    """
    Route handler to render the user home page.

    Returns:
        Response: Renders the user home page template with product data.
    """
    if "userid" in session:
        with get_db_cursor() as (sqliteConnection, cursor):
            # Fetching all the products from the database
            cursor.execute(f"SELECT {PRODUCT_COLUMNS} FROM Products")
            products = cursor.fetchall()
        return render_template("userHome.html", products=products)
    else:
        return redirect("/login")


@customer_bp.route("/editAddress")
def editAddress():
    """
    Route handler to render the page for editing the user's address.

    Returns:
        Response: Renders the editAddress.html template with the user's current address.
                  If the user is not logged in, redirects to the login page.
                  If there is an error fetching the user's address, renders an error page.
    """
    if "userid" in session:
        userid = session["userid"]
        try:
            with get_db_cursor() as (sqliteConnection, cursor):
                # Retrieve the user's current address
                cursor.execute("SELECT Address FROM CustomerData WHERE CustomerID = ?", (userid,))
                user_address = cursor.fetchone()[0]
            return render_template("editAddress.html", user_address=user_address)
        except sqlite3.Error as error:
            print("Error fetching user's address:", error)
            return render_template("error.html", message="Error fetching user's address. Please try again later.")
    else:
        return redirect("/login")


@customer_bp.route("/updateAddress", methods=["POST"])
def updateAddress():
    """
    Route handler to update the user's address.

    Returns:
        Response: Redirects to the user's cart page after updating the address.
                  If the user is not logged in, redirects to the login page.
                  If there is an error updating the address, renders an error page.
    """
    if "userid" in session:
        userid = session["userid"]
        new_address = request.form.get("newAddress")
        try:
            with get_db_cursor() as (sqliteConnection, cursor):
                # Update the user's address in the database
                cursor.execute("UPDATE CustomerData SET Address = ? WHERE CustomerID = ?", (new_address, userid))
                sqliteConnection.commit()
            # Redirect back to the user's cart page after updating the address
            return redirect("/userCart")
        except sqlite3.Error as error:
            print("Error updating address:", error)
            return render_template("error.html", message="Error updating address. Please try again later.")
    else:
        return redirect("/login")


@customer_bp.route("/userProfile")
def userProfile():
    """
    Renders the user profile page with the customer data if the user is logged in.

    Returns:
        flask.Response: Rendered template for the user profile page.
        Redirects user to login page if not logged in.
    """
    # Check if user is logged in
    if "userid" in session:
        # Retrieve user ID from session
        userID = session["userid"]

        try:
            # Attempt to fetch customer data based on user ID
            customerData = fetch_customer_data(userID)

        except sqlite3.Error as error:
            # Handle database error if fetching data fails
            print("Error fetching customer data:", error)
            # Flash error message to user interface
            flash("Error fetching customer data. Please try again later.", "error")

        # Render user profile page with fetched customer data
        return render_template("userProfile.html", customerData=customerData)

    else:
        # Redirect user to login page if not logged in
        return redirect("/login")


@customer_bp.route("/updatePassword", methods=["POST"])
def updatePassword():
    """
    Updates the user's password if the user is logged in and the request method is POST.

    Returns:
        flask.Response: Rendered template for the user profile page with a success or error message.
        Redirects user to login page if not logged in.
    """
    # Check if user is logged in
    if "userid" in session:
        # Get user ID from session
        userID = session["userid"]
        msg = None  # Initialize message variable
        try:
            with get_db_cursor() as (sqliteConnection, cursor):
                # Check if the request method is POST
                if request.method == "POST":
                    # Get form data
                    oldPassword = request.form.get("old_password")
                    validatePassword = request.form.get("validate_password")
                    newPassword = request.form.get("new_password")
                    confirmPassword = request.form.get("confirm_password")

                    # Validate old password
                    if oldPassword == validatePassword:
                        # Check if new password matches confirm password
                        if newPassword == confirmPassword:
                            # Update password in the database
                            cursor.execute(
                                "UPDATE CustomerData SET Password = ?, ConfirmPassword = ? WHERE CustomerID = ?",
                                (newPassword, confirmPassword, userID),
                            )
                            sqliteConnection.commit()
                            msg = "Password updated successfully"  # Set success message
                        else:
                            msg = "New Password and Confirm Password does not match"  # Set error message
                    else:
                        msg = "The current password is invalid. Please enter a valid password"  # Set error message
        except sqlite3.Error as error:
            # Handle database error
            print("Error cancelling order:", error)
            flash("Error cancelling order. Please try again later.", "error")  # Flash error message

        # Fetch customer data and render user profile template with updated message
        customerData = fetch_customer_data(userID)  # Function to fetch customer data
        return render_template("userProfile.html", customerData=customerData, msg=msg)
    else:
        # Redirect to login page if user is not logged in
        return redirect("/login")
