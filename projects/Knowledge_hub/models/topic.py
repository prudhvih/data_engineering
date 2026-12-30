from . import db

class Topic(db.Model):
    __tablename__ = "topics"

    topic_id = db.Column(db.Integer, primary_key=True)

    subject_id = db.Column(
        db.Integer,
        db.ForeignKey("subjects.subject_id"),
        nullable=False
    )

    parent_topic_id = db.Column(
        db.Integer,
        db.ForeignKey("topics.topic_id"),
        nullable=True
    )

    topic_name = db.Column(db.String(150), nullable=False)

    subject = db.relationship("Subject", back_populates="topics")

    parent = db.relationship(
        "Topic",
        remote_side=[topic_id],
        back_populates="children"
    )

    children = db.relationship(
        "Topic",
        back_populates="parent"
    )

    articles = db.relationship(
        "Article",
        back_populates="topic"
    )