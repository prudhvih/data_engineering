from . import db

class Article(db.Model):
    __tablename__ = "articles"

    article_id = db.Column(db.Integer, primary_key=True)

    topic_id = db.Column(
        db.Integer,
        db.ForeignKey("topics.topic_id"),
        nullable=False
    )

    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text)

    topic = db.relationship("Topic", back_populates="articles")