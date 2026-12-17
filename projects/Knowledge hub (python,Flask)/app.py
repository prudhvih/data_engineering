from flask import Flask
from config import Config
from models import db

from models.subject import Subject
from models.topic import Topic
from models.article import Article

from routes.home import home_bp
from routes.content import content_bp

from routes.admin import admin_bp

app = Flask(__name__)

app.config.from_object(Config)

db.init_app(app)

app.register_blueprint(home_bp)
app.register_blueprint(content_bp)
app.register_blueprint(admin_bp)


@app.route("/init-db")
def init_db():

    db.create_all()

    return "Database tables created!"

@app.context_processor
def inject_subjects():
    subjects = Subject.query.order_by(
        Subject.subject_name
    ).all()

    return dict(nav_subjects=subjects)


if __name__ == "__main__":

    app.run(debug=True)