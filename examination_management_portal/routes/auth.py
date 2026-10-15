from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from core.extensions import db
from core.models import User, ExaminerProfile, StudentProfile

auth_bp=Blueprint("auth", __name__)


def go_home(user):
    return redirect(url_for(user.role+".dashboard"))


@auth_bp.route("/")
def index():
    if current_user.is_authenticated:
        return go_home(current_user)
    return redirect(url_for("auth.login"))


@auth_bp.route("/dashboard")
@login_required
def dashboard():
    return go_home(current_user)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return go_home(current_user)
    if request.method=="POST":
        u=User.query.filter_by(email=request.form["email"].strip().lower()).first()
        if not u or not u.check_password(request.form["password"]):
            flash("Invalid email or password", "danger")
        elif not u.active:
            flash("Your account is deactivated", "danger")
        else:
            login_user(u)
            return go_home(u)
    return render_template("auth/login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))


@auth_bp.route("/register/student", methods=["GET", "POST"])
def register_student():
    if request.method=="POST":
        f=request.form
        email=f["email"].strip().lower()
        roll=f["roll_no"].strip()
        if User.query.filter_by(email=email).first():
            flash("Email already registered", "danger")
        elif StudentProfile.query.filter_by(roll_no=roll).first():
            flash("Roll number already registered", "danger")
        else:
            u=User(name=f["name"].strip(), email=email, role="student")
            u.set_password(f["password"])
            db.session.add(u)
            db.session.flush()
            db.session.add(StudentProfile(user_id=u.id, roll_no=roll, contact=f["contact"].strip()))
            db.session.commit()
            flash("Registered. Please log in.", "success")
            return redirect(url_for("auth.login"))
    return render_template("auth/register_student.html")


@auth_bp.route("/register/examiner", methods=["GET", "POST"])
def register_examiner():
    if request.method=="POST":
        f=request.form
        email=f["email"].strip().lower()
        if User.query.filter_by(email=email).first():
            flash("Email already registered", "danger")
        else:
            u=User(name=f["name"].strip(), email=email, role="examiner")
            u.set_password(f["password"])
            db.session.add(u)
            db.session.flush()
            db.session.add(ExaminerProfile(user_id=u.id, contact=f["contact"].strip(),
                                           department=f["department"].strip()))
            db.session.commit()
            flash("Registered. Wait for Admin approval, then log in.", "success")
            return redirect(url_for("auth.login"))
    return render_template("auth/register_examiner.html")


@auth_bp.route("/pending")
@login_required
def pending():
    return render_template("examiner/pending_approval.html")