
from flask import Blueprint, render_template, request
from models.subject import Subject
from models.topic import Topic
from models.article import Article

import markdown
from markupsafe import Markup

content_bp = Blueprint("content", __name__)



@content_bp.route('/subject/<slug>')
def subject_page(slug):

    subject = Subject.query.filter_by(slug=slug).first_or_404()

    topics = Topic.query.filter_by(
        subject_id=subject.subject_id,
        parent_topic_id=None
    ).order_by(Topic.topic_id).all()

    topic_id = request.args.get('topic_id', type=int)

    selected_topic = None

    if topic_id:
        selected_topic = Topic.query.filter_by(
            topic_id=topic_id,
            subject_id=subject.subject_id
        ).first_or_404()

        # Convert Markdown content into HTML
        for article in selected_topic.articles:
            article.article_html = Markup(
                markdown.markdown(
                    article.content or "",
                    extensions=['fenced_code', 'tables']
                )
            )

    return render_template(
        'subject.html',
        subject=subject,
        topics=topics,
        selected_topic=selected_topic
    )

# @content_bp.route("/subject/<slug>")
# def subject_page(slug):

#     subject = Subject.query.filter_by(
#         slug=slug
#     ).first_or_404()

#     # Get top-level topics
#     topics = Topic.query.filter_by(
#         subject_id=subject.subject_id,
#         parent_topic_id=None
#     ).order_by(Topic.topic_name).all()

#     # Get selected topic from URL
#     selected_topic_id = request.args.get(
#         "topic_id", type=int
#     )

#     selected_topic = None

#     if selected_topic_id:
#         selected_topic = Topic.query.filter_by(
#             topic_id=selected_topic_id,
#             subject_id=subject.subject_id
#         ).first_or_404()

#     elif topics:
#         selected_topic = topics[0]

#     return render_template(
#         "subject.html",
#         subject=subject,
#         topics=topics,
#         selected_topic=selected_topic
#     )


@content_bp.route("/topic/<int:topic_id>")
def topic_page(topic_id):

    topic = Topic.query.get_or_404(topic_id)

    return render_template(
        "topic.html",
        topic=topic
    )


@content_bp.route("/article/<int:article_id>")
def article_page(article_id):

    article = Article.query.get_or_404(article_id)

    html = markdown.markdown(
        article.content or "",
        extensions=["fenced_code", "tables"]
    )

    return render_template(
        "article.html",
        article=article,
        article_html=markdown(html)
    )
