from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from core.extensions import db
from core.models import User, Course, Examination, Rubric, Slot, Booking, ExaminerProfile, StudentProfile
from utils.decorators import check_role

admin_bp=Blueprint("admin", __name__, url_prefix="/admin")

EXAM_TYPES=["Viva", "Practical", "Project Demo", "Assessment"]
STATUSES=["Draft", "Slot Creation", "Booking Open", "Closed", "Completed"]


# ---------------------------------------------------------- Dashboard
@admin_bp.route("/dashboard")
def dashboard():
    blocked=check_role("admin")
    if blocked:
        return blocked

    counts={
        "courses": Course.query.count(),
        "exams": Examination.query.count(),
        "examiners": ExaminerProfile.query.count(),
        "students": StudentProfile.query.count(),
        "slots": Slot.query.count(),
        "bookings": Booking.query.count(),
    }
    pending=ExaminerProfile.query.filter_by(status="Pending").count()
    return render_template("admin/dashboard.html", counts=counts, pending=pending)


# --------------------------------------------------------- Courses
@admin_bp.route("/courses")
def courses():
    blocked=check_role("admin")
    if blocked:
        return blocked

    all_courses=Course.query.order_by(Course.code).all()
    return render_template("admin/courses.html", courses=all_courses)


@admin_bp.route("/courses/add", methods=["GET", "POST"])
def add_course():
    blocked=check_role("admin")
    if blocked:
        return blocked

    if request.method=="POST":
        code=request.form["code"].strip().upper()
        name=request.form["name"].strip()
        description=request.form["description"].strip()

        if Course.query.filter_by(code=code).first():
            flash("This course code already exists", "danger")
        else:
            course=Course(code=code, name=name, description=description)
            db.session.add(course)
            db.session.commit()
            flash("Course added", "success")
            return redirect(url_for("admin.courses"))

    return render_template("admin/course_form.html", course=None)


@admin_bp.route("/courses/<int:course_id>/edit", methods=["GET", "POST"])
def edit_course(course_id):
    blocked=check_role("admin")
    if blocked:
        return blocked

    course=db.get_or_404(Course, course_id)

    if request.method=="POST":
        code=request.form["code"].strip().upper()

        # is the new code already used by some OTHER course?
        other=Course.query.filter_by(code=code).first()
        if other and other.id!=course.id:
            flash("This course code already exists", "danger")
        else:
            course.code=code
            course.name=request.form["name"].strip()
            course.description=request.form["description"].strip()
            course.status=request.form["status"]
            db.session.commit()
            flash("Course updated", "success")
            return redirect(url_for("admin.courses"))

    return render_template("admin/course_form.html", course=course)


@admin_bp.route("/courses/<int:course_id>/delete", methods=["POST"])
def delete_course(course_id):
    blocked=check_role("admin")
    if blocked:
        return blocked

    course=db.get_or_404(Course, course_id)

    if len(course.exams)>0:
        flash("Cannot delete: this course has examinations. Mark it Inactive instead.", "danger")
    else:
        db.session.delete(course)
        db.session.commit()
        flash("Course deleted", "success")
    return redirect(url_for("admin.courses"))


# --------------------------------------------------------- Examiners
@admin_bp.route("/examiners")
def examiners():
    blocked=check_role("admin")
    if blocked:
        return blocked

    all_examiners=ExaminerProfile.query.all()
    return render_template("admin/examiners.html", examiners=all_examiners)


@admin_bp.route("/examiners/<int:examiner_id>/approve", methods=["POST"])
def approve_examiner(examiner_id):
    blocked=check_role("admin")
    if blocked:
        return blocked

    profile=db.get_or_404(ExaminerProfile, examiner_id)
    profile.status="Approved"
    profile.user.active=True
    db.session.commit()
    flash(profile.user.name+" is approved", "success")
    return redirect(url_for("admin.examiners"))


@admin_bp.route("/examiners/<int:examiner_id>/deactivate", methods=["POST"])
def deactivate_examiner(examiner_id):
    blocked=check_role("admin")
    if blocked:
        return blocked

    profile=db.get_or_404(ExaminerProfile, examiner_id)
    profile.status="Deactivated"
    profile.user.active=False     # they can no longer log in
    db.session.commit()
    flash(profile.user.name+" is deactivated", "warning")
    return redirect(url_for("admin.examiners"))