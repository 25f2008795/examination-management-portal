from datetime import datetime, date
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import current_user
from core.extensions import db
from core.models import ExaminerProfile, Examination, Slot, Booking, Evaluation, EvaluationScore
from utils.decorators import check_role

examiner_bp=Blueprint("examiner", __name__, url_prefix="/examiner")


@examiner_bp.before_request
def only_examiner():
    return check_role("examiner")


def my_profile():
    return ExaminerProfile.query.filter_by(user_id=current_user.id).first()


def get_my_slot(slot_id, profile):
    slot=db.get_or_404(Slot, slot_id)
    if slot.examiner_id!=profile.id:
        abort(403)
    return slot


def count_booked(slot):
    total=0
    for b in slot.bookings:
        if b.status!="Cancelled":
            total=total+1
    return total


def has_clash(profile, day, start, end, skip_id=None):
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


@examiner_bp.route("/dashboard")
def dashboard():
    profile=my_profile()

    booked=0
    pending=0
    for slot in profile.slots:
        for b in slot.bookings:
            if b.status=="Booked":
                pending=pending+1
            if b.status!="Cancelled":
                booked=booked+1

    return render_template("examiner/dashboard.html", profile=profile,
                           booked=booked, pending=pending)


@examiner_bp.route("/exams")
def exams():
    return render_template("examiner/exams.html", exams=my_profile().exams)


@examiner_bp.route("/slots")
def slots():
    profile=my_profile()
    my_slots=Slot.query.filter_by(examiner_id=profile.id).order_by(Slot.date, Slot.start_time).all()
    return render_template("examiner/slots.html", slots=my_slots)


@examiner_bp.route("/exams/<int:exam_id>/slots/add", methods=["GET", "POST"])
def add_slot(exam_id):
    profile=my_profile()
    exam=db.get_or_404(Examination, exam_id)

    if profile not in exam.examiners:
        abort(403)

    if not exam.slot_creation_open:
        flash("Slot creation is not open for this examination", "danger")
        return redirect(url_for("examiner.exams"))

    if request.method=="POST":
        day, start, end, capacity, error=read_slot_form(request.form)
        if error is None and has_clash(profile, day, start, end):
            error="You already have a slot at this time"

        if error:
            flash(error, "danger")
        else:
            slot=Slot(exam_id=exam.id, examiner_id=profile.id, date=day,
                      start_time=start, end_time=end,
                      capacity=capacity, available_seats=capacity)
            db.session.add(slot)
            db.session.commit()
            flash("Slot created", "success")
            return redirect(url_for("examiner.slots"))

    return render_template("examiner/slot_form.html", slot=None, exam=exam)


@examiner_bp.route("/slots/<int:slot_id>/edit", methods=["GET", "POST"])
def edit_slot(slot_id):
    profile=my_profile()
    slot=get_my_slot(slot_id, profile)

    if slot.exam.booking_started:
        flash("Booking has started, so this slot can no longer be changed", "danger")
        return redirect(url_for("examiner.slots"))

    if request.method=="POST":
        day, start, end, capacity, error=read_slot_form(request.form)
        booked=count_booked(slot)

        if error is None and capacity<booked:
            error="Capacity cannot be less than the "+str(booked)+" student(s) already booked"
        if error is None and has_clash(profile, day, start, end, slot.id):
            error="You already have a slot at this time"

        if error:
            flash(error, "danger")
        else:
            slot.date=day
            slot.start_time=start
            slot.end_time=end
            slot.capacity=capacity
            slot.available_seats=capacity-booked
            slot.refresh_status()
            db.session.commit()
            flash("Slot updated", "success")
            return redirect(url_for("examiner.slots"))

    return render_template("examiner/slot_form.html", slot=slot, exam=slot.exam)


@examiner_bp.route("/slots/<int:slot_id>/delete", methods=["POST"])
def delete_slot(slot_id):
    slot=get_my_slot(slot_id, my_profile())

    if slot.exam.booking_started:
        flash("Booking has started, so this slot can no longer be removed", "danger")
    elif len(slot.bookings)>0:
        flash("This slot has booking records, so it cannot be removed", "danger")
    else:
        db.session.delete(slot)
        db.session.commit()
        flash("Slot removed", "success")
    return redirect(url_for("examiner.slots"))


@examiner_bp.route("/slots/<int:slot_id>/students")
def booked_students(slot_id):
    slot=get_my_slot(slot_id, my_profile())

    # leave out cancelled bookings
    bookings=[]
    for b in slot.bookings:
        if b.status!="Cancelled":
            bookings.append(b)

    return render_template("examiner/booked_students.html", slot=slot, bookings=bookings)


@examiner_bp.route("/bookings/<int:booking_id>/evaluate", methods=["GET", "POST"])
def evaluate(booking_id):
    profile=my_profile()
    booking=db.get_or_404(Booking, booking_id)

    if booking.slot.examiner_id!=profile.id:
        abort(403)
    if booking.status=="Cancelled":
        flash("This booking was cancelled", "danger")
        return redirect(url_for("examiner.booked_students", slot_id=booking.slot_id))

    exam=booking.exam
    if len(exam.rubrics)==0:
        flash("The Admin has not added rubric criteria for this examination yet", "warning")
        return redirect(url_for("examiner.booked_students", slot_id=booking.slot_id))

    if request.method=="POST":
        error=None
        total=0
        entered=[]
        for r in exam.rubrics:
            m=float(request.form["marks_"+str(r.id)])
            if m<0 or m>r.max_marks:
                error=r.criterion+": marks must be between 0 and "+str(r.max_marks)
            entered.append((r, m))
            total=total+m

        if error:
            flash(error, "danger")
        else:
            ev=booking.evaluation
            if ev is None:
                ev=Evaluation(booking_id=booking.id)
                db.session.add(ev)

            ev.scores=[]
            for r, m in entered:
                ev.scores.append(EvaluationScore(rubric_id=r.id, marks=m))
            ev.total_marks=total
            ev.remarks=request.form["remarks"].strip()
            ev.status="Submitted"
            booking.status="Completed"

            all_done=True
            for b in booking.slot.bookings:
                if b.status=="Booked":
                    all_done=False
            if all_done:
                booking.slot.status="Completed"

            db.session.commit()
            flash("Marks submitted", "success")
            return redirect(url_for("examiner.booked_students", slot_id=booking.slot_id))

    old={}
    remarks=""
    if booking.evaluation:
        remarks=booking.evaluation.remarks or ""
        for sc in booking.evaluation.scores:
            old[sc.rubric_id]=sc.marks

    return render_template("examiner/evaluate.html", booking=booking, exam=exam,
                           old=old, remarks=remarks)