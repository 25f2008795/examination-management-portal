from datetime import date
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import current_user
from core.extensions import db
from core.models import StudentProfile, Examination, Slot, Booking
from utils.decorators import check_role
from utils.helpers import book_slot, cancel_booking

student_bp=Blueprint("student", __name__, url_prefix="/student")

EXAM_TYPES=["Viva", "Practical", "Project Demo", "Assessment"]


def my_profile():
    return StudentProfile.query.filter_by(user_id=current_user.id).first()


# ---------------------------------------------------------- Dashboard
@student_bp.route("/dashboard")
def dashboard():
    blocked=check_role("student")
    if blocked:
        return blocked

    profile=my_profile()

    # exams whose booking is open right now
    open_exams=[]
    for e in Examination.query.all():
        if e.booking_open:
            open_exams.append(e)

    # slots that still have seats, in those exams
    open_slots=[]
    for e in open_exams:
        for s in e.slots:
            if s.status=="Available" and s.available_seats>0:
                open_slots.append(s)

    # my upcoming bookings
    upcoming=[]
    for b in profile.bookings:
        if b.status=="Booked" and b.slot.date>=date.today():
            upcoming.append(b)

    # my published results
    results=[]
    for b in profile.bookings:
        if b.status=="Completed" and b.evaluation and b.exam.results_published:
            results.append(b)

    return render_template("student/dashboard.html", open_exams=open_exams,
                           open_slots=open_slots, upcoming=upcoming, results=results)


# -------------------------------------------- Browse / search examinations
@student_bp.route("/exams")
def exams():
    blocked=check_role("student")
    if blocked:
        return blocked

    q=request.args.get("q", "").strip().lower()
    exam_type=request.args.get("type", "")
    status=request.args.get("status", "")

    found=[]
    for e in Examination.query.filter(Examination.status!="Draft").all():
        # search in exam name, course code and course name
        if q and q not in e.name.lower() and q not in e.course.code.lower() and q not in e.course.name.lower():
            continue
        if exam_type and e.exam_type!=exam_type:
            continue
        if status and e.status!=status:
            continue
        found.append(e)

    return render_template("student/exams.html", exams=found, types=EXAM_TYPES,
                           q=q, exam_type=exam_type, status=status)


@student_bp.route("/exams/<int:exam_id>")
def exam_detail(exam_id):
    blocked=check_role("student")
    if blocked:
        return blocked

    exam=db.get_or_404(Examination, exam_id)
    profile=my_profile()

    # do I already hold a booking for this exam?
    my_booking=None
    for b in profile.bookings:
        if b.exam_id==exam.id and b.status!="Cancelled":
            my_booking=b

    return render_template("student/exam_detail.html", exam=exam, my_booking=my_booking)


# ------------------------------------------------------ Book / cancel
@student_bp.route("/slots/<int:slot_id>/book", methods=["POST"])
def book(slot_id):
    blocked=check_role("student")
    if blocked:
        return blocked

    slot=db.get_or_404(Slot, slot_id)
    error=book_slot(my_profile(), slot)
    if error:
        flash(error, "danger")
        return redirect(url_for("student.exam_detail", exam_id=slot.exam_id))

    flash("Slot booked successfully", "success")
    return redirect(url_for("student.bookings"))


@student_bp.route("/bookings/<int:booking_id>/cancel", methods=["POST"])
def cancel(booking_id):
    blocked=check_role("student")
    if blocked:
        return blocked

    booking=db.get_or_404(Booking, booking_id)

    # a student can cancel only his own booking
    if booking.student_id!=my_profile().id:
        flash("This is not your booking", "danger")
        return redirect(url_for("student.bookings"))

    error=cancel_booking(booking)
    if error:
        flash(error, "danger")
    else:
        flash("Booking cancelled", "success")
    return redirect(url_for("student.bookings"))


# -------------------------------------------- Booking status and history
@student_bp.route("/bookings")
def bookings():
    blocked=check_role("student")
    if blocked:
        return blocked

    profile=my_profile()
    all_bookings=Booking.query.filter_by(student_id=profile.id).order_by(Booking.id.desc()).all()
    return render_template("student/bookings.html", bookings=all_bookings)


# ------------------------------------------------------------ Results
@student_bp.route("/results")
def results():
    blocked=check_role("student")
    if blocked:
        return blocked

    shown=[]
    for b in my_profile().bookings:
        if b.status=="Completed" and b.evaluation and b.exam.results_published:
            shown.append(b)
    return render_template("student/results.html", bookings=shown)


# ------------------------------------------------------------ Profile
@student_bp.route("/profile", methods=["GET", "POST"])
def profile():
    blocked=check_role("student")
    if blocked:
        return blocked

    me=my_profile()

    if request.method=="POST":
        new_password=request.form["password"]
        if new_password!="" and len(new_password)<6:
            flash("Password must be at least 6 characters", "danger")
        else:
            current_user.name=request.form["name"].strip()
            me.contact=request.form["contact"].strip()
            if new_password!="":
                current_user.set_password(new_password)
            db.session.commit()
            flash("Profile updated", "success")
            return redirect(url_for("student.profile"))

    return render_template("student/profile.html", me=me)