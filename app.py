from datetime import datetime
from textblob import TextBlob

from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

# Configuration
app.config["SECRET_KEY"] = "feedsphere-development-secret-change-later"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///feedback.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Database
db = SQLAlchemy(app)

# Login manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


# USER DATABASE MODEL
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)

    # FEEDBACK DATABASE MODEL
class Feedback(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    category = db.Column(db.String(100), nullable=False)

    rating = db.Column(db.Integer, nullable=False)

    message = db.Column(db.Text, nullable=False)

    is_anonymous = db.Column(
        db.Boolean,
        default=False
    )

    sentiment = db.Column(db.String(20))

    polarity = db.Column(db.Float)

    status = db.Column(
        db.String(30),
        default="Pending"
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )


# Load logged-in user
@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# HOME PAGE
@app.route("/")
def home():
    return render_template("index.html")


# ABOUT PAGE
@app.route("/about")
def about():
    return render_template("about.html")


# REGISTER PAGE
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not username or not email or not password:
            flash("Please fill in all required fields.", "error")
            return redirect(url_for("register"))

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
            return redirect(url_for("register"))

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            flash("Email already registered. Please log in.", "error")
            return redirect(url_for("register"))

        hashed_password = generate_password_hash(password)

        new_user = User(
            username=username,
            email=email,
            password=hashed_password
        )

        db.session.add(new_user)
        db.session.commit()

        flash("Registration successful! Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


# LOGIN PAGE
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            flash("Welcome back!", "success")
            return redirect(url_for("home"))

        flash("Invalid email or password.", "error")

    return render_template("login.html")


# LOGOUT
@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have logged out successfully.", "success")
    return redirect(url_for("home"))

# FEEDBACK SUBMISSION
@app.route("/feedback", methods=["GET", "POST"])
@login_required
def feedback():

    if request.method == "POST":

        category = request.form.get("category", "").strip()
        rating = request.form.get("rating", type=int)
        message = request.form.get("message", "").strip()
        anonymous = request.form.get("anonymous") == "on"

        if not category or not rating or not message:
            flash("Please complete all required fields.", "error")
            return redirect(url_for("feedback"))

        if rating < 1 or rating > 5:
            flash("Please select a valid rating.", "error")
            return redirect(url_for("feedback"))

        if len(message) < 5 or len(message) > 2000:
            flash("Feedback must contain 5 to 2000 characters.", "error")
            return redirect(url_for("feedback"))

        # AI SENTIMENT ANALYSIS
        analysis = TextBlob(message).sentiment

        if analysis.polarity > 0:
            sentiment = "Positive"
        elif analysis.polarity < 0:
            sentiment = "Negative"
        else:
            sentiment = "Neutral"

        new_feedback = Feedback(
            user_id=current_user.id,
            category=category,
            rating=rating,
            message=message,
            is_anonymous=anonymous,
            sentiment=sentiment,
            polarity=analysis.polarity
        )

        db.session.add(new_feedback)
        db.session.commit()

        return redirect(url_for("thankyou"))

    return render_template("feedback.html")


# THANK YOU PAGE
@app.route("/thankyou")
@login_required
def thankyou():
    return render_template("thankyou.html")


# MY FEEDBACK PAGE
@app.route("/my-feedback")
@login_required
def my_feedback():

    records = Feedback.query.filter_by(
        user_id=current_user.id
    ).order_by(
        Feedback.created_at.desc()
    ).all()

    return render_template(
        "my_feedback.html",
        records=records
    )

# ADMIN DASHBOARD
@app.route("/admin")
@login_required
def admin():
    records = Feedback.query.order_by(
        Feedback.created_at.desc()
    ).all()

    total_feedback = Feedback.query.count()

    positive = Feedback.query.filter_by(
        sentiment="Positive"
    ).count()

    negative = Feedback.query.filter_by(
        sentiment="Negative"
    ).count()

    neutral = Feedback.query.filter_by(
        sentiment="Neutral"
    ).count()

    return render_template(
        "admin.html",
        records=records,
        total_feedback=total_feedback,
        positive=positive,
        negative=negative,
        neutral=neutral
    )


# ANALYTICS DASHBOARD
@app.route("/analytics")
@login_required
def analytics():
    total_feedback = Feedback.query.count()

    positive = Feedback.query.filter_by(
        sentiment="Positive"
    ).count()

    negative = Feedback.query.filter_by(
        sentiment="Negative"
    ).count()

    neutral = Feedback.query.filter_by(
        sentiment="Neutral"
    ).count()

    return render_template(
        "analytics.html",
        total_feedback=total_feedback,
        positive=positive,
        negative=negative,
        neutral=neutral
    )



# USER PROFILE
@app.route("/profile")
@login_required
def profile():
    total_feedback = Feedback.query.filter_by(
        user_id=current_user.id
    ).count()

    positive_feedback = Feedback.query.filter_by(
        user_id=current_user.id,
        sentiment="Positive"
    ).count()

    negative_feedback = Feedback.query.filter_by(
        user_id=current_user.id,
        sentiment="Negative"
    ).count()

    return render_template(
        "profile.html",
        total_feedback=total_feedback,
        positive_feedback=positive_feedback,
        negative_feedback=negative_feedback
    )




@app.route("/edit-profile", methods=["GET", "POST"])
@login_required
def edit_profile():

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()

        if not username or not email:
            flash("All fields are required.", "error")
            return redirect(url_for("edit_profile"))

        existing_user = User.query.filter(
            User.email == email,
            User.id != current_user.id
        ).first()

        if existing_user:
            flash("This email is already registered.", "error")
            return redirect(url_for("edit_profile"))

        current_user.username = username
        current_user.email = email

        db.session.commit()

        flash("Profile updated successfully!", "success")
        return redirect(url_for("profile"))

    return render_template("edit_profile.html")

# CREATE DATABASE TABLES
with app.app_context():
    db.create_all()

# RUN APPLICATION
if __name__ == "__main__":
    app.run(debug=True)
