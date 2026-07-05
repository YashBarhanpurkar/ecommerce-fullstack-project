"""
One-time setup script: creates EcommerceDB.db (if it doesn't already exist)
with the tables the app needs, plus a default admin account and a handful
of sample products.

Run it once before starting the app:

    python database/init_db.py
"""

import os
import sqlite3

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
DB_PATH = os.path.join(BASE_DIR, "EcommerceDB.db")

# Sample products inserted on first run.
SAMPLE_PRODUCTS = [
    (100, "Pen", 10.99, "Description of Pen", "Stationary", "/static/pen.jpeg"),
    (101, "Pencil", 5.99, "Description of Pencil", "Stationary", "/static/pencil.jpeg"),
    (102, "Eraser", 10, "Description of Eraser", "Stationary", "/static/eraser.jpeg"),
    (103, "TV", 20000, "Description of TV", "Electronics", "/static/tv.jpeg"),
    (104, "Mobile", 14999.99, "Description of Mobile", "Electronics", "/static/mobile.jpeg"),
    (105, "Smart Watch", 3999.99, "Description of Smart Watch", "Electronics", "/static/smartwatch.jpeg"),
    (106, "Curtains", 599, "Description of Curtains", "Home Decor", "/static/curtains.jpeg"),
    (107, "Flower Vase", 999.99, "Description of Flower Vase", "Home Decor", "/static/flowervase.jpeg"),
    (108, "Table", 10000, "Description of Table", "Home Decor", "/static/table.jpeg"),
    (109, "Headphones", 2999.99, "Description of Headphones", "Electronics", "/static/headphones.jpeg"),
]


def main(db_path=DB_PATH):
    sqliteConnection = sqlite3.connect(db_path)
    cursor = sqliteConnection.cursor()
    print("Successfully connected to Data Base")

    # Creating Customers Table
    cursor.execute('''CREATE TABLE IF NOT EXISTS CustomerData(
        CustomerID INTEGER,
        CustomerName VARCHAR(50) NOT NULL,
        Email VARCHAR(50) UNIQUE,
        Password VARCHAR(30),
        ConfirmPassword VARCHAR(30),
        Address VARCHAR(100),
        PRIMARY KEY(CustomerID)
    );''')
    print("Customer Table created successfully")

    # Creating Admin Table
    cursor.execute('''CREATE TABLE IF NOT EXISTS AdminData(
        AdminID INTEGER,
        AdminName VARCHAR(50),
        Password VARCHAR(30),
        Email VARCHAR(30),
        PRIMARY KEY(AdminID)
    );''')
    print("Admin table created successfully")

    # Inserting a dummy admin
    cursor.execute("INSERT OR IGNORE INTO AdminData VALUES(1000000,'Admin','Adminpassword1#','admin@gmail.com')")
    print("Data inserted successfully")

    # Creating Products Table
    cursor.execute('''CREATE TABLE IF NOT EXISTS Products(
    ProductID INTEGER PRIMARY KEY,
    ProductName VARCHAR(50) NOT NULL,
    ProductPrice REAL,
    ProductDescription TEXT,
    ProductCategory VARCHAR(50),
    ProductImage TEXT
    );''')
    print("Products Table created successfully")

    for product in SAMPLE_PRODUCTS:
        cursor.execute(
            "INSERT OR IGNORE INTO Products(ProductId, ProductName, ProductPrice, ProductDescription, "
            "ProductCategory, ProductImage) VALUES (?,?,?,?,?,?)",
            product,
        )
    sqliteConnection.commit()
    print("Inserted products successfully")

    # Creating a cart table
    cursor.execute('''CREATE TABLE IF NOT EXISTS Cart(
        UserID INTEGER,
        ProductID INTEGER,
        Quantity INTEGER,
        Amount REAL,
        FOREIGN KEY(UserID) REFERENCES CustomerData(CustomerID),
        FOREIGN KEY(ProductID) REFERENCES Products(ProductID)
    );''')
    print("Cart Table created successfully")

    # Creating Orders Table
    cursor.execute('''CREATE TABLE IF NOT EXISTS OrderDetails(
    OrderID INTEGER NOT NULL,
    OrderName VARCHAR(50),
    CustomerID INTEGER,
    ProductID INTEGER NOT NULL,
    Amount REAL,
    Quantity INTEGER,
    OrderStatus VARCHAR(15),
    Address VARCHAR(100),
    OrderedDate DATE,
    ArrivingDate DATE,
    DeliveredDate DATE,
    CancelledDate DATE,
    ReturnedDate DATE,
    Feedback TEXT,
    FOREIGN KEY(CustomerID) REFERENCES CustomerData(CustomerID),
    FOREIGN KEY(ProductID) REFERENCES Products(ProductID),
    CONSTRAINT PK_Order PRIMARY KEY (OrderID, ProductID)
    );''')
    print("Orders Table created successfully")

    # Closing the Data Base Connection
    cursor.close()
    sqliteConnection.close()
    print("Closing the Data Base")


if __name__ == "__main__":
    main()
