import random

from flask import Blueprint, redirect, render_template, request, session

from ..db import get_db_cursor
from logging_config.config import logger

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login")
def login():
    """
    Renders the login page.

    Returns:
        str: Rendered login page template.
    """
    return render_template("login.html")


@auth_bp.route("/loginValidate", methods=["GET", "POST"])
def loginValidate():
    """
    Validates user login.

    If the login is successful, redirects the user to their respective home page (admin or user).
    If the login fails, renders the login page with an error message.

    Returns:
        str: Redirects to the appropriate page based on user type, or renders login page with error message.
    """
    if request.method == "POST":
        # Fetching userid and password from the login page
        userid = request.form["UserID"]
        password = request.form["Password"]

        with get_db_cursor() as (sqliteConnection, cursor):
            cursor.execute(
                "SELECT AdminID, AdminName, Password, Email FROM AdminData WHERE AdminID = ? AND Password = ?",
                (userid, password),
            )
            admin = cursor.fetchone()
            # If the user is an admin, redirecting to admin home page
            if admin:
                session["adminId"] = userid
                session["adminName"] = admin[1]
                logger.info("Admin %s logged in", userid)
                return redirect("/adminHome")
            cursor.execute(
                "SELECT CustomerID, CustomerName, Email, Password, ConfirmPassword, Address "
                "FROM CustomerData WHERE CustomerID = ? AND Password = ?",
                (userid, password),
            )
            user = cursor.fetchone()
        # If the user is a customer, redirecting to user home page
        if user:
            session["userid"] = userid
            session["username"] = user[1]
            logger.info("Customer %s(%s) logged in", user[1], userid)
            return redirect("/userHome")
        # Displaying error message if the username or password is invalid
        else:
            msg = "Invalid User ID or Password"
            return render_template("login.html", msg=msg)
    return render_template("login.html")


@auth_bp.route("/register")
def register():
    """
    Renders the registration page.

    Returns:
        str: Rendered registration page template.
    """
    return render_template("register.html")


@auth_bp.route("/registervalidate", methods=["POST", "GET"])
def regValidate():
    """
    Validates user registration.

    If the registration is successful, renders an acknowledgement page with the registered user's information.
    If the registration fails, renders the registration page with an error message.

    Returns:
        str: Renders acknowledgement page on successful registration, or renders registration page with error message.
    """
    if request.method == "POST":
        try:
            # Catching the data posted by the registration page
            name = request.form["Name"]
            email = request.form["Email"]
            address = request.form["Address"]
            password = request.form["Password"]
            confirm = request.form["ConfirmPassword"]

            with get_db_cursor() as (sqliteConnection, cursor):
                # Checking if Email already exists in the DataBase
                cursor.execute("SELECT Email FROM CustomerData WHERE Email=?", (email,))
                existingEmail = cursor.fetchone()
                if existingEmail:
                    return render_template("register.html", msg="Email Already Exists")

                # Generating a random 7 digit CustomerID and inserting data into the database
                cursor.execute("SELECT CustomerID FROM CustomerData")
                customerIdList = [row[0] for row in cursor.fetchall()]
                # Checking if the generated CustomerID already exists
                while True:
                    custId = random.randint(1000100, 9999999)
                    if custId not in customerIdList:
                        break

                # Inserting the registered customer's information into the Database
                cursor.execute(
                    """INSERT INTO CustomerData
                (CustomerID,CustomerName,Email,Address,Password,ConfirmPassword)
                VALUES (?,?,?,?,?,?)""",
                    [custId, name, email, address, password, confirm],
                )
                sqliteConnection.commit()
                # Sending relevant information to display on the acknowledgement page
                cursor.execute(
                    "SELECT CustomerID,CustomerName,Email FROM CustomerData WHERE CustomerID = ?", (custId,)
                )
                rows = cursor.fetchone()
                logger.info("Customer %s(%s) registered successfully", name, custId)
                return render_template("acknowledgement.html", rows=rows)
        except Exception:
            msg = "Error while Inserting Data"
            return render_template("result.html", msg=msg)


@auth_bp.route("/logout")
def logout():
    """
    Logs out the user or admin by removing their session information.

    Returns:
        flask.Response: Redirects user to the login page after successfully logging out.
    """
    if "userid" in session:
        session.pop("userid")
        return redirect("/login")
    elif "adminId" in session:
        session.pop("adminId")
        return redirect("/login")
    else:
        return redirect("/login")
