import os

# Root of the project (one level up from the app/ package)
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))


class Config:
    """Central place for app configuration."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "my_secret_key")
    DATABASE_PATH = os.environ.get(
        "DATABASE_PATH", os.path.join(BASE_DIR, "EcommerceDB.db")
    )
