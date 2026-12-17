import hmac
import os
import secrets

from flask import (
    Blueprint, abort, current_app, flash, redirect,
    render_template, request, session, url_for
)
from models import db
from models.subject import Subject
from models.topic import Topic
from models.article import Article

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def admin_login_required(view):
    from functools import wraps

    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("is_admin"):
            return redirect(url_for("admin.login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def valid_csrf():
    submitted = request.form.get("csrf_token", "")
    stored = session.get("csrf_token", "")
    return bool(submitted and stored and hmac.compare_digest(submitted, stored))


def require_csrf():
    if not valid_csrf():
        abort(400, description="Invalid or missing form security token. Please refresh and try again.")


@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("is_admin"):
        return redirect(url_for("admin.dashboard"))

    if request.method == "POST":
        require_csrf()
        username = os.getenv("ADMIN_USERNAME", "")
        password = os.getenv("ADMIN_PASSWORD", "")

        if not username or not password:
            flash("Set ADMIN_USERNAME and ADMIN_PASSWORD in your .env file first.", "error")
        else:
            entered_username = request.form.get("username", "")
            entered_password = request.form.get("password", "")
            username_ok = hmac.compare_digest(entered_username, username)
            password_ok = hmac.compare_digest(entered_password, password)

            if username_ok and password_ok:
                session.clear()
                session["is_admin"] = True
                session["csrf_token"] = secrets.token_urlsafe(32)
                flash("Welcome to the admin dashboard.", "success")
                return redirect(url_for("admin.dashboard"))

            flash("Incorrect username or password.", "error")

    session.setdefault("csrf_token", secrets.token_urlsafe(32))
    return render_template("admin/login.html")


@admin_bp.route("/logout", methods=["POST"])
@admin_login_required
def logout():
    require_csrf()
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("admin.login"))


@admin_bp.route("/")
@admin_login_required
def dashboard():
    return render_template(
        "admin/dashboard.html",
        subject_count=Subject.query.count(),
        topic_count=Topic.query.count(),
        article_count=Article.query.count()
    )


# SUBJECTS
@admin_bp.route("/subjects")
@admin_login_required
def subjects():
    rows = Subject.query.order_by(Subject.subject_id).all()
    return render_template("admin/subjects.html", subjects=rows)


@admin_bp.route("/subjects/new", methods=["GET", "POST"])
@admin_login_required
def subject_new():
    if request.method == "POST":
        require_csrf()
        id = request.form.get("subject_id",  type=int)
        name = request.form.get("subject_name", "").strip()
        slug = request.form.get("slug", "").strip().lower()
        

        if not name or not slug or not id:
            flash("Subject name and slug are required.", "error")
        elif Subject.query.filter_by(slug=slug).first():
            flash("That slug is already in use.", "error")
        elif Subject.query.filter_by(subject_id=id).first():
                    flash("That ID is already in use.", "error")    
        else:
            db.session.add(Subject(subject_id=id,subject_name=name, slug=slug))
            db.session.commit()
            flash("Subject created.", "success")
            return redirect(url_for("admin.subjects"))

    return render_template("admin/subject_form.html", subject=None)


@admin_bp.route("/subjects/<int:subject_id>/edit", methods=["GET", "POST"])
@admin_login_required
def subject_edit(subject_id):
    subject = Subject.query.get_or_404(subject_id)

    if request.method == "POST":
        require_csrf()
        name = request.form.get("subject_name", "").strip()
        slug = request.form.get("slug", "").strip().lower()
        duplicate = Subject.query.filter(
            Subject.slug == slug,
            Subject.subject_id != subject_id
        ).first()

        if not name or not slug:
            flash("Subject name and slug are required.", "error")
        elif duplicate:
            flash("That slug is already in use.", "error")
        else:
            subject.subject_name = name
            subject.slug = slug
            db.session.commit()
            flash("Subject updated.", "success")
            return redirect(url_for("admin.subjects"))

    return render_template("admin/subject_form.html", subject=subject)


@admin_bp.route("/subjects/<int:subject_id>/delete", methods=["POST"])
@admin_login_required
def subject_delete(subject_id):
    require_csrf()
    subject = Subject.query.get_or_404(subject_id)
    if subject.topics:
        flash("This subject still has topics. Delete or move its topics first.", "error")
    else:
        db.session.delete(subject)
        db.session.commit()
        flash("Subject deleted.", "success")
    return redirect(url_for("admin.subjects"))


# TOPICS
@admin_bp.route("/topics")
@admin_login_required
def topics():
    rows = Topic.query.order_by(Topic.topic_id, Topic.topic_name).all()
    return render_template("admin/topics.html", topics=rows)


@admin_bp.route("/topics/new", methods=["GET", "POST"])
@admin_login_required
def topic_new():
    subjects = Subject.query.order_by(Subject.subject_name).all()
    if request.method == "POST":
        require_csrf()
        topic_id = request.form.get("topic_id", type=int)
        name = request.form.get("topic_name", "").strip()
        subject_id = request.form.get("subject_id", type=int)
        parent_id = request.form.get("parent_topic_id", type=int) or None
        subject = db.session.get(Subject, subject_id) if subject_id else None
        parent = db.session.get(Topic, parent_id) if parent_id else None

        if not name or not subject or not topic_id:
            flash("enter a NEW topic_id and Choose a subject and enter a topic name.", "error")
        elif parent and parent.subject_id != subject.subject_id:
            flash("The parent topic must belong to the selected subject.", "error")
        else:
            db.session.add(Topic(
                topic_id = topic_id,
                subject_id=subject.subject_id,
                parent_topic_id=parent.topic_id if parent else None,
                topic_name=name
            ))
            db.session.commit()
            flash("Topic created.", "success")
            return redirect(url_for("admin.topics"))

    return render_template("admin/topic_form.html", subjects=subjects, topics=Topic.query.all(), topic=None)


@admin_bp.route("/topics/<int:topic_id>/edit", methods=["GET", "POST"])
@admin_login_required
def topic_edit(topic_id):
    topic = Topic.query.get_or_404(topic_id)
    subjects = Subject.query.order_by(Subject.subject_name).all()
    possible_parents = Topic.query.filter(
        Topic.subject_id == topic.subject_id,
        Topic.topic_id != topic_id
    ).order_by(Topic.topic_name).all()

    if request.method == "POST":
        require_csrf()
        topic_id_u = request.form.get("topic_id", type=int)
        name = request.form.get("topic_name", "").strip()
        subject_id = request.form.get("subject_id", type=int)
        parent_id = request.form.get("parent_topic_id", type=int) or None
        subject = db.session.get(Subject, subject_id) if subject_id else None
        parent = db.session.get(Topic, parent_id) if parent_id else None

        if not name or not subject or not topic_id_u:
            flash("Choose a subject and enter a topic name.", "error")
        elif parent_id == topic_id:
            flash("A topic cannot be its own parent.", "error")
        elif parent and parent.subject_id != subject.subject_id:
            flash("The parent topic must belong to the selected subject.", "error")
        else:
            topic.topic_id = topic_id_u
            topic.topic_name = name
            topic.subject_id = subject.subject_id
            topic.parent_topic_id = parent.topic_id if parent else None
            db.session.commit()
            flash("Topic updated.", "success")
            return redirect(url_for("admin.topics"))

    return render_template(
        "admin/topic_form.html", subjects=subjects,
        topics=possible_parents, topic=topic
    )


@admin_bp.route("/topics/<int:topic_id>/delete", methods=["POST"])
@admin_login_required
def topic_delete(topic_id):
    require_csrf()
    topic = Topic.query.get_or_404(topic_id)
    if topic.children or topic.articles:
        flash("This topic has child topics or articles. Remove those first.", "error")
    else:
        db.session.delete(topic)
        db.session.commit()
        flash("Topic deleted.", "success")
    return redirect(url_for("admin.topics"))


# ARTICLES
@admin_bp.route("/articles")
@admin_login_required
def articles():
    rows = Article.query.order_by(Article.article_id.desc()).all()
    return render_template("admin/articles.html", articles=rows)


@admin_bp.route("/articles/new", methods=["GET", "POST"])
@admin_login_required
def article_new():
    topics = Topic.query.order_by(Topic.topic_name).all()
    if request.method == "POST":
        require_csrf()
        article_id = request.form.get("article_id", type=int)
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        topic_id = request.form.get("topic_id", type=int)
        topic = db.session.get(Topic, topic_id) if topic_id else None

        if not title or not topic or not article_id:
            flash("Article title and topic are required.", "error")
        else:
            db.session.add(Article(article_id = article_id,title=title, content=content, topic_id=topic.topic_id))
            db.session.commit()
            flash("Article created.", "success")
            return redirect(url_for("admin.articles"))

    return render_template("admin/article_form.html", topics=topics, article=None)


@admin_bp.route("/articles/<int:article_id>/edit", methods=["GET", "POST"])
@admin_login_required
def article_edit(article_id):
    article = Article.query.get_or_404(article_id)
    topics = Topic.query.order_by(Topic.topic_name).all()

    if request.method == "POST":
        require_csrf()
        article_id_u = request.form.get("article_id", type=int)
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        topic_id = request.form.get("topic_id", type=int)
        topic = db.session.get(Topic, topic_id) if topic_id else None

        if not title or not topic or not article_id_u:
            flash("Article title and topic are required.", "error")
        else:
            article.article_id = article_id_u
            article.title = title
            article.content = content
            article.topic_id = topic.topic_id
            db.session.commit()
            flash("Article updated.", "success")
            return redirect(url_for("admin.articles"))

    return render_template("admin/article_form.html", topics=topics, article=article)


@admin_bp.route("/articles/<int:article_id>/delete", methods=["POST"])
@admin_login_required
def article_delete(article_id):
    require_csrf()
    article = Article.query.get_or_404(article_id)
    db.session.delete(article)
    db.session.commit()
    flash("Article deleted.", "success")
    return redirect(url_for("admin.articles"))
