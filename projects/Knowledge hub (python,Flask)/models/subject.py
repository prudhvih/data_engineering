from . import db

class Subject(db.Model):
    __tablename__ = "subjects"

    subject_id = db.Column(db.Integer, primary_key=True)
    subject_name = db.Column(db.String(100), nullable=False)
    slug = db.Column(db.String(100), unique=True, nullable=False)

    topics = db.relationship(
        "Topic",
        back_populates="subject",
        cascade="all, delete-orphan"
    )