from flask import Flask

from .config import Config


def create_app(config_object=Config):
    """
    Application factory.

    Creates and configures the Flask app, registering every feature's
    blueprint. Templates and static assets live inside this package
    (app/templates, app/static) so Flask picks them up automatically.
    """
    app = Flask(__name__)
    app.config.from_object(config_object)

    from .routes.main import main_bp
    from .routes.auth import auth_bp
    from .routes.admin import admin_bp
    from .routes.customer import customer_bp
    from .routes.cart import cart_bp
    from .routes.orders import orders_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(customer_bp)
    app.register_blueprint(cart_bp)
    app.register_blueprint(orders_bp)

    return app
