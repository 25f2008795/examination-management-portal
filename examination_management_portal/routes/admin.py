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

# ------------------------------------------------------ small helpers
def to_date(text):
    # "2026-10-20" -> a date. Empty text -> None
    if text=="":
        return None
    return datetime.strptime(text, "%Y-%m-%d").date()


def check_exam_form(form):
    # returns an error message, or None if everything is fine
    if int(form["duration"])<=0 or int(form["max_marks"])<=0:
        return "Duration and maximum marks must be more than 0"

    slot_start=to_date(form["slot_creation_start"])
    slot_end=to_date(form["slot_creation_end"])
    book_start=to_date(form["booking_start"])
    book_end=to_date(form["booking_end"])

    if slot_end<slot_start:
        return "Slot creation end date is before its start date"
    if book_end<book_start:
        return "Booking end date is before its start date"
    if book_start<slot_start:
        return "Booking cannot start before slot creation starts"
    return None


def fill_exam(exam, form):
    # copy the form values into the exam object
    exam.course_id=int(form["course_id"])
    exam.name=form["name"].strip()
    exam.exam_type=form["exam_type"]
    exam.duration=int(form["duration"])
    exam.max_marks=int(form["max_marks"])
    exam.slot_creation_start=to_date(form["slot_creation_start"])
    exam.slot_creation_end=to_date(form["slot_creation_end"])
    exam.booking_start=to_date(form["booking_start"])
    exam.booking_end=to_date(form["booking_end"])


def rubric_total(exam, skip_id=None):
    # adds up the rubric marks of an exam (skipping one rubric if asked)
    total=0
    for r in exam.rubrics:
        if r.id!=skip_id:
            total=total+r.max_marks
    return total


# ------------------------------------------------------- Examinations
@admin_bp.route("/exams")
def exams():
    blocked=check_role("admin")
    if blocked:
        return blocked

    all_exams=Examination.query.order_by(Examination.id.desc()).all()
    return render_template("admin/exams.html", exams=all_exams, statuses=STATUSES)


@admin_bp.route("/exams/add", methods=["GET", "POST"])
def add_exam():
    blocked=check_role("admin")
    if blocked:
        return blocked

    if request.method=="POST":
        error=check_exam_form(request.form)
        if error:
            flash(error, "danger")
        else:
            exam=Examination()
            fill_exam(exam, request.form)
            db.session.add(exam)
            db.session.commit()
            flash("Examination created. Now assign examiners and add rubrics.", "success")
            return redirect(url_for("admin.exams"))

    courses=Course.query.filter_by(status="Active").all()
    return render_template("admin/exam_form.html", exam=None, courses=courses, types=EXAM_TYPES)


@admin_bp.route("/exams/<int:exam_id>/edit", methods=["GET", "POST"])
def edit_exam(exam_id):
    blocked=check_role("admin")
    if blocked:
        return blocked

    exam=db.get_or_404(Examination, exam_id)

    if request.method=="POST":
        error=check_exam_form(request.form)
        if error:
            flash(error, "danger")
        else:
            fill_exam(exam, request.form)
            db.session.commit()
            flash("Examination updated", "success")
            return redirect(url_for("admin.exams"))

    courses=Course.query.all()
    return render_template("admin/exam_form.html", exam=exam, courses=courses, types=EXAM_TYPES)


@admin_bp.route("/exams/<int:exam_id>/delete", methods=["POST"])
def delete_exam(exam_id):
    blocked=check_role("admin")
    if blocked:
        return blocked

    exam=db.get_or_404(Examination, exam_id)

    # keep history safe: no deleting if slots or bookings exist
    if len(exam.slots)>0 or len(exam.bookings)>0:
        flash("Cannot delete: this exam already has slots or bookings. Close it instead.", "danger")
    else:
        db.session.delete(exam)
        db.session.commit()
        flash("Examination deleted", "success")
    return redirect(url_for("admin.exams"))


# This one route opens and closes slot creation and booking
@admin_bp.route("/exams/<int:exam_id>/status", methods=["POST"])
def change_status(exam_id):
    blocked=check_role("admin")
    if blocked:
        return blocked

    exam=db.get_or_404(Examination, exam_id)
    new_status=request.form["status"]

    if new_status in STATUSES:
        exam.status=new_status
        db.session.commit()
        flash("Status changed to "+new_status, "success")
    return redirect(url_for("admin.exams"))


# ---------------------------------------------- Assign examiners to exam
@admin_bp.route("/exams/<int:exam_id>/examiners", methods=["GET", "POST"])
def exam_examiners(exam_id):
    blocked=check_role("admin")
    if blocked:
        return blocked

    exam=db.get_or_404(Examination, exam_id)

    if request.method=="POST":
        chosen_ids=request.form.getlist("examiner_ids")   # list of ticked boxes
        exam.examiners=[]                                  # clear old list
        for id_text in chosen_ids:
            profile=db.session.get(ExaminerProfile, int(id_text))
            if profile and profile.status=="Approved":
                exam.examiners.append(profile)
        db.session.commit()
        flash("Examiners updated", "success")
        return redirect(url_for("admin.exams"))

    approved=ExaminerProfile.query.filter_by(status="Approved").all()
    return render_template("admin/exam_examiners.html", exam=exam, approved=approved)


# ------------------------------------------------------------ Rubrics
@admin_bp.route("/exams/<int:exam_id>/rubrics")
def rubrics(exam_id):
    blocked=check_role("admin")
    if blocked:
        return blocked

    exam=db.get_or_404(Examination, exam_id)
    return render_template("admin/rubrics.html", exam=exam, total=rubric_total(exam))


@admin_bp.route("/exams/<int:exam_id>/rubrics/add", methods=["POST"])
def add_rubric(exam_id):
    blocked=check_role("admin")
    if blocked:
        return blocked

    exam=db.get_or_404(Examination, exam_id)
    marks=int(request.form["max_marks"])

    if marks<=0:
        flash("Marks must be more than 0", "danger")
    elif rubric_total(exam)+marks>exam.max_marks:
        flash("Rubric marks cannot go above the exam's maximum marks ("+str(exam.max_marks)+")", "danger")
    else:
        r=Rubric(exam_id=exam.id,
                 criterion=request.form["criterion"].strip(),
                 max_marks=marks,
                 weightage=float(request.form["weightage"] or 0),
                 description=request.form["description"].strip())
        db.session.add(r)
        db.session.commit()
        flash("Criterion added", "success")
    return redirect(url_for("admin.rubrics", exam_id=exam.id))


@admin_bp.route("/rubrics/<int:rubric_id>/edit", methods=["GET", "POST"])
def edit_rubric(rubric_id):
    blocked=check_role("admin")
    if blocked:
        return blocked

    rubric=db.get_or_404(Rubric, rubric_id)

    if request.method=="POST":
        marks=int(request.form["max_marks"])
        others=rubric_total(rubric.exam, rubric.id)    # total without this one

        if marks<=0 or others+marks>rubric.exam.max_marks:
            flash("Marks must be more than 0 and the total cannot go above "+str(rubric.exam.max_marks), "danger")
        else:
            rubric.criterion=request.form["criterion"].strip()
            rubric.max_marks=marks
            rubric.weightage=float(request.form["weightage"] or 0)
            rubric.description=request.form["description"].strip()
            db.session.commit()
            flash("Criterion updated", "success")
            return redirect(url_for("admin.rubrics", exam_id=rubric.exam_id))

    return render_template("admin/rubric_form.html", rubric=rubric)


@admin_bp.route("/rubrics/<int:rubric_id>/delete", methods=["POST"])
def delete_rubric(rubric_id):
    blocked=check_role("admin")
    if blocked:
        return blocked

    rubric=db.get_or_404(Rubric, rubric_id)
    exam_id=rubric.exam_id
    db.session.delete(rubric)
    db.session.commit()
    flash("Criterion deleted", "success")
    return redirect(url_for("admin.rubrics", exam_id=exam_id))

# ------------------------------------------------------ All slots
@admin_bp.route("/slots")
def slots():
    blocked=check_role("admin")
    if blocked:
        return blocked

    all_slots=Slot.query.order_by(Slot.date, Slot.start_time).all()
    return render_template("admin/slots.html", slots=all_slots)


# ---------------------------------------------------- Change examiner
@admin_bp.route("/slots/<int:slot_id>/examiner", methods=["GET", "POST"])
def change_examiner(slot_id):
    blocked=check_role("admin")
    if blocked:
        return blocked

    slot=db.get_or_404(Slot, slot_id)

    if request.method=="POST":
        new=db.session.get(ExaminerProfile, int(request.form["examiner_id"]))

        error=None
        if new is None or new.status!="Approved":
            error="Please choose an approved examiner"
        elif new.id==slot.examiner_id:
            error="This examiner is already assigned to the slot"
        else:
            # the new examiner must not have another slot at the same time
            for s in new.slots:
                if s.status!="Cancelled" and s.date==slot.date:
                    if slot.start_time<s.end_time and s.start_time<slot.end_time:
                        error="That examiner already has a slot at this time"

        if error:
            flash(error, "danger")
        else:
            slot.examiner_id=new.id
            # make sure the new examiner is also assigned to this exam
            if new not in slot.exam.examiners:
                slot.exam.examiners.append(new)
            db.session.commit()
            flash("Examiner changed", "success")
            return redirect(url_for("admin.slots"))

    approved=ExaminerProfile.query.filter_by(status="Approved").all()
    return render_template("admin/change_examiner.html", slot=slot, approved=approved)


# ----------------------------------------------------- All bookings
@admin_bp.route("/bookings")
def bookings():
    blocked=check_role("admin")
    if blocked:
        return blocked

    all_bookings=Booking.query.order_by(Booking.id.desc()).all()
    return render_template("admin/bookings.html", bookings=all_bookings)


# ----------------------------------------------- Reschedule a booking
@admin_bp.route("/bookings/<int:booking_id>/reschedule", methods=["GET", "POST"])
def reschedule(booking_id):
    blocked=check_role("admin")
    if blocked:
        return blocked

    booking=db.get_or_404(Booking, booking_id)

    if booking.status!="Booked":
        flash("Only a booked booking can be rescheduled", "danger")
        return redirect(url_for("admin.bookings"))

    # slots of the same exam, with a free seat, other than the current one
    choices=[]
    for s in booking.exam.slots:
        if s.id!=booking.slot_id and s.status=="Available" and s.available_seats>0:
            choices.append(s)

    if request.method=="POST":
        new_slot=db.session.get(Slot, int(request.form["slot_id"]))

        if new_slot is None or new_slot not in choices:
            flash("Please choose a valid slot with a free seat", "danger")
        else:
            old_slot=booking.slot

            old_slot.available_seats=old_slot.available_seats+1    # free the old seat
            old_slot.refresh_status()
            new_slot.available_seats=new_slot.available_seats-1    # take the new seat
            new_slot.refresh_status()

            booking.slot_id=new_slot.id
            booking.note="Rescheduled by admin"
            db.session.commit()
            flash("Booking rescheduled", "success")
            return redirect(url_for("admin.bookings"))

    return render_template("admin/reschedule.html", booking=booking, choices=choices)


# ------------------------------------------------------------ Students
@admin_bp.route("/students")
def students():
    blocked=check_role("admin")
    if blocked:
        return blocked

    all_students=StudentProfile.query.all()
    return render_template("admin/students.html", students=all_students)


# ---------------------------------------------------- Publish results
@admin_bp.route("/exams/<int:exam_id>/publish", methods=["POST"])
def publish_results(exam_id):
    blocked=check_role("admin")
    if blocked:
        return blocked

    exam=db.get_or_404(Examination, exam_id)
    if exam.results_published:
        exam.results_published=False
        flash("Results hidden from students", "warning")
    else:
        exam.results_published=True
        flash("Results published. Students can now see them.", "success")
    db.session.commit()
    return redirect(url_for("admin.exams"))


# -------------------------------------------------------------- Search
@admin_bp.route("/search")
def search():
    blocked=check_role("admin")
    if blocked:
        return blocked

    q=request.args.get("q", "").strip().lower()
    found_students=[]
    found_examiners=[]
    found_exams=[]
    found_bookings=[]

    if q!="":
        for s in StudentProfile.query.all():
            if q in s.user.name.lower() or q in s.roll_no.lower() or q==str(s.id):
                found_students.append(s)

        for e in ExaminerProfile.query.all():
            if q in e.user.name.lower() or q==str(e.id):
                found_examiners.append(e)

        for x in Examination.query.all():
            if q in x.name.lower() or q in x.course.code.lower() or q==str(x.id):
                found_exams.append(x)

        for b in Booking.query.all():
            if q==str(b.id) or q in b.student.user.name.lower() or q in b.exam.name.lower():
                found_bookings.append(b)

    return render_template("admin/search.html", q=q, students=found_students,
                           examiners=found_examiners, exams=found_exams,
                           bookings=found_bookings)