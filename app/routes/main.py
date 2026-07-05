from flask import Blueprint, render_template

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def homePage():
    """
    Renders the home page.

    Returns:
        str: Rendered home page template.
    """
    return render_template("homePage.html")
