from datetime import datetime, date
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import current_user
from core.extensions import db
from core.models import ExaminerProfile, Examination, Slot, Booking, Evaluation, EvaluationScore
from utils.decorators import check_role

examiner_bp=Blueprint("examiner", __name__, url_prefix="/examiner")


# ------------------------------------------------------ small helpers
def my_profile():
    # the ExaminerProfile of the logged-in examiner
    return ExaminerProfile.query.filter_by(user_id=current_user.id).first()


def get_my_slot(slot_id, profile):
    # find a slot, and stop if it belongs to another examiner
    slot=db.get_or_404(Slot, slot_id)
    if slot.examiner_id!=profile.id:
        abort(403)
    return slot


def count_booked(slot):
    # number of students in a slot (cancelled bookings do not count)
    total=0
    for b in slot.bookings:
        if b.status!="Cancelled":
            total=total+1
    return total


def has_clash(profile, day, start, end, skip_id=None):
    # True if this examiner already has a slot that overlaps this time
    for s in profile.slots:
        if s.id!=skip_id and s.status!="Cancelled" and s.date==day:
            if start<s.end_time and s.start_time<end:
                return True
    return False


def read_slot_form(form):
    # returns (day, start, end, capacity, error)
    day=datetime.strptime(form["date"], "%Y-%m-%d").date()
    start=datetime.strptime(form["start_time"], "%H:%M").time()
    end=datetime.strptime(form["end_time"], "%H:%M").time()
    capacity=int(form["capacity"])

    error=None
    if day<date.today():
        error="The date cannot be in the past"
    elif end<=start:
        error="End time must be after start time"
    elif capacity<1:
        error="Capacity must be at least 1"
    return day, start, end, capacity, error


# ---------------------------------------------------------- Dashboard
@examiner_bp.route("/dashboard")
def dashboard():
    blocked=check_role("examiner")
    if blocked:
        return blocked

    profile=my_profile()

    booked=0
    pending=0
    for slot in profile.slots:
        for b in slot.bookings:
            if b.status=="Booked":      # booked but not evaluated yet
                pending=pending+1
            if b.status!="Cancelled":
                booked=booked+1

    return render_template("examiner/dashboard.html", profile=profile,
                           booked=booked, pending=pending)


# -------------------------------------------------- Assigned examinations
@examiner_bp.route("/exams")
def exams():
    blocked=check_role("examiner")
    if blocked:
        return blocked

    profile=my_profile()
    return render_template("examiner/exams.html", exams=profile.exams)


# ------------------------------------------------------------- Slots
@examiner_bp.route("/slots")
def slots():
    blocked=check_role("examiner")
    if blocked:
        return blocked

    profile=my_profile()
    my_slots=Slot.query.filter_by(examiner_id=profile.id).order_by(Slot.date, Slot.start_time).all()
    return render_template("examiner/slots.html", slots=my_slots)


@examiner_bp.route("/exams/<int:exam_id>/slots/add", methods=["GET", "POST"])
def add_slot(exam_id):
    blocked=check_role("examiner")
    if blocked:
        return blocked

    profile=my_profile()
    exam=db.get_or_404(Examination, exam_id)

    # rule 1: the exam must be assigned to this examiner
    if profile not in exam.examiners:
        abort(403)

    # rule 2: slots can be created only during the slot creation period
    if not