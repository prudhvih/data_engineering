from app import app
from models import db
from models.subject import Subject
from models.topic import Topic
from models.article import Article

with app.app_context():

    db.create_all()

    # Subjects
    sql = Subject(
        subject_id=1,
        subject_name="SQL",
        slug="sql"
    )

    python = Subject(
        subject_id=2,
        subject_name="Python",
        slug="python"
    )

    pyspark = Subject(
        subject_id=3,
        subject_name="PySpark",
        slug="pyspark"
    )

    db.session.add_all([sql, python, pyspark])
    db.session.flush()

    # SQL topics
    joins = Topic(
        topic_id=1002,
        subject_id=1,
        topic_name="Joins"
    )

    windows = Topic(
        topic_id = 1003,
        subject_id=1,
        topic_name="Window Functions"
    )

    fundamentals = Topic(
        topic_id=1001,
        subject=sql,
        topic_name="SQL Fundamentals"
    )

    # Nested topics
    inner_join = Topic(
        topic_id =1004,
        subject_id=1,
        parent_topic_id=1002,
        topic_name="Inner Join"
    )

    left_join = Topic(
        topic_id =1005,
        subject_id=1,
        parent_topic_id=1002,
        topic_name="Left Join"
    )

    row_number = Topic(
        topic_id =1007,
        subject_id=1,
        parent_topic_id=1003,
        topic_name="ROW_NUMBER"
    )

    db.session.add_all([
        joins,
        windows,
        fundamentals,
        inner_join,
        left_join,
        row_number
    ])

    db.session.flush()

    # Articles
    article = Article(
        article_id = 1,
        topic_id=1004,
        title="Understanding Inner Join",
        content="""
            # Inner Join

            An INNER JOIN returns records
            that have matching values in both tables.

            ## Example

            ```sql
            SELECT *
            FROM employees e
            INNER JOIN departments d
            ON e.department_id = d.department_id;"""
                )


    db.session.add(article)

    db.session.commit()

    print("Database seeded successfully!")