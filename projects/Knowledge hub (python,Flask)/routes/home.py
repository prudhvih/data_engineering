from flask import Blueprint, render_template
from models.subject import Subject

home_bp = Blueprint("home", __name__)

@home_bp.route("/")
def index():

    subjects = Subject.query.order_by(
        Subject.subject_id
    ).all()

    return render_template(
        "index.html",
        subjects=subjects
    )