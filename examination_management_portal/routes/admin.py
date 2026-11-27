from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from core.extensions import db
from core.models import Course, Examination, Rubric, Slot, Booking, ExaminerProfile, StudentProfile
from utils.decorators import check_role
admin_bp=Blueprint("admin", __name__, url_prefix="/admin")
EXAM_TYPES=["Viva", "Practical", "Project Demo", "Assessment"]
STATUSES=["Draft", "Slot Creation", "Booking Open", "Closed", "Completed"]

@admin_bp.before_request
def only_admin():
    return check_role("admin")
def to_date(text):
    # "2026-10-20" -> a date
    return datetime.strptime(text, "%Y-%m-%d").date()

def rubric_total(exam, skip_id=None):
    total=0
    for r in exam.rubrics:
        if r.id!=skip_id:
            total=total+r.max_marks
    return total

def save_exam(exam):
    f=request.form
    if int(f["duration"])<=0 or int(f["max_marks"])<=0:
        flash("Duration and maximum marks must be more than 0", "danger")
        return False
    exam.course_id=int(f["course_id"])
    exam.name=f["name"].strip()
    exam.exam_type= f["exam_type"]
    exam.duration=int(f["duration"])
    exam.max_marks=int(f["max_marks"])
    db.session.add(exam)
    db.session.commit()
    return True
def set_status(examiner_id, status):
    profile=db.get_or_404(ExaminerProfile, examiner_id)
    profile.status=status
    profile.user.active= (status=="Approved")     # deactivated users cannot log in
    db.session.commit()
    flash(profile.user.name+" is "+status.lower(), "success")
    return redirect(url_for("admin.examiners"))

@admin_bp.route("/dashboard")
def dashboard():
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

@admin_bp.route("/courses")
def courses():
    all_courses=Course.query.order_by(Course.code).all()
    return render_template("admin/courses.html", courses=all_courses)


@admin_bp.route("/courses/add", methods=["GET", "POST"])
def add_course():
    if request.method=="POST":
        code=request.form["code"].strip().upper()
        if Course.query.filter_by(code=code).first():
            flash("This course code already exists", "danger")
        else:
            db.session.add(Course(code=code, name=request.form["name"].strip()))
            db.session.commit()
            flash("Course added", "success")
            return redirect(url_for("admin.courses"))
    return render_template("admin/course_form.html", course=None)
@admin_bp.route("/courses/<int:course_id>/edit", methods=["GET", "POST"])
def edit_course(course_id):
    course=db.get_or_404(Course, course_id)
    if request.method=="POST":
        code=request.form["code"].strip().upper()
        other=Course.query.filter_by(code=code).first()
        if other and other.id!=course.id:
            flash("This course code already exists", "danger")
        else:
            course.code=code
            course.name=request.form["name"].strip()
            course.status=request.form["status"]
            db.session.commit()
            flash("Course updated", "success")
            return redirect(url_for("admin.courses"))
    return render_template("admin/course_form.html", course=course)


@admin_bp.route("/courses/<int:course_id>/delete", methods=["POST"])
def delete_course(course_id):
    course=db.get_or_404(Course, course_id)
    if len(course.exams)>0:
        flash("Cannot delete: this course has examinations. Mark it Inactive instead.", "danger")
    else:
        db.session.delete(course)
        db.session.commit()
        flash("Course deleted", "success")
    return redirect(url_for("admin.courses"))


@admin_bp.route("/examiners")
def examiners():
    return render_template("admin/examiners.html", examiners=ExaminerProfile.query.all())
@admin_bp.route("/examiners/<int:examiner_id>/approve", methods=["POST"])
def approve_examiner(examiner_id):
    return set_status(examiner_id, "Approved")

@admin_bp.route("/examiners/<int:examiner_id>/deactivate", methods=["POST"])
def deactivate_examiner(examiner_id):
    return set_status(examiner_id, "Deactivated")


@admin_bp.route("/exams")
def exams():
    all_exams=Examination.query.order_by(Examination.id.desc()).all()
    return render_template("admin/exams.html", exams=all_exams)

@admin_bp.route("/exams/add", methods=["GET", "POST"])
def add_exam():
    if request.method=="POST" and save_exam(Examination()):
        flash("Examination created. Set its timeline, assign examiners and add rubrics.", "success")
        return redirect(url_for("admin.exams"))
    courses=Course.query.filter_by(status="Active").all()
    return render_template("admin/exam_form.html", exam=None, courses=courses, types=EXAM_TYPES)

@admin_bp.route("/exams/<int:exam_id>/edit", methods=["GET", "POST"])
def edit_exam(exam_id):
    exam=db.get_or_404(Examination, exam_id)
    if request.method=="POST" and save_exam(exam):
        flash("Examination updated", "success")
        return redirect(url_for("admin.exams"))
    return render_template("admin/exam_form.html", exam=exam, courses=Course.query.all(), types=EXAM_TYPES)

@admin_bp.route("/exams/<int:exam_id>/timeline", methods=["GET", "POST"])
def timeline(exam_id):
    exam=db.get_or_404(Examination, exam_id)
    if request.method=="POST":
        f=request.form
        slot_start=to_date(f["slot_creation_start"])
        slot_end=to_date(f["slot_creation_end"])
        book_start=to_date(f["booking_start"])
        book_end=to_date(f["booking_end"])
        if slot_end<slot_start or book_end<book_start:
            flash("An end date cannot be before its start date", "danger")
        else:
            exam.slot_creation_start=slot_start
            exam.slot_creation_end=slot_end
            exam.booking_start=book_start
            exam.booking_end=book_end
            exam.status=f["status"]
            db.session.commit()
            flash("Timeline saved", "success")
            return redirect(url_for("admin.exams"))
    return render_template("admin/timeline.html", exam=exam, statuses=STATUSES)

@admin_bp.route("/exams/<int:exam_id>/delete", methods=["POST"])
def delete_exam(exam_id):
    exam=db.get_or_404(Examination, exam_id)
    if len(exam.slots)>0 or len(exam.bookings)>0:
        flash("Cannot delete: this exam already has slots or bookings.", "danger")
    else:
        db.session.delete(exam)
        db.session.commit()
        flash("Examination deleted", "success")
    return redirect(url_for("admin.exams"))

@admin_bp.route("/exams/<int:exam_id>/examiners", methods=["GET", "POST"])
def exam_examiners(exam_id):
    exam=db.get_or_404(Examination, exam_id)
    if request.method=="POST":
        exam.examiners=[]                                   # clear the old list
        for id_text in request.form.getlist("examiner_ids"):  # ticked boxes
            profile=db.session.get(ExaminerProfile, int(id_text))
            if profile and profile.status=="Approved":
                exam.examiners.append(profile)
        db.session.commit()
        flash("Examiners updated", "success")
        return redirect(url_for("admin.exams"))
    approved=ExaminerProfile.query.filter_by(status="Approved").all()
    return render_template("admin/exam_examiners.html", exam=exam, approved=approved)


@admin_bp.route("/exams/<int:exam_id>/publish", methods=["POST"])
def publish_results(exam_id):
    exam=db.get_or_404(Examination, exam_id)
    exam.results_published=not exam.results_published
    db.session.commit()
    flash("Results published" if exam.results_published else "Results hidden", "success")
    return redirect(url_for("admin.exams"))

@admin_bp.route("/exams/<int:exam_id>/rubrics")
def rubrics(exam_id):
    exam=db.get_or_404(Examination, exam_id)
    return render_template("admin/rubrics.html", exam=exam, total=rubric_total(exam))

@admin_bp.route("/exams/<int:exam_id>/rubrics/add", methods=["POST"])
def add_rubric(exam_id):
    exam=db.get_or_404(Examination, exam_id)
    f=request.form
    marks=int(f["max_marks"])
    if marks<=0 or rubric_total(exam)+marks>exam.max_marks:
        flash("Marks must be more than 0 and the total cannot go above "+str(exam.max_marks), "danger")
    else:
        db.session.add(Rubric(exam_id=exam.id, criterion=f["criterion"].strip(), max_marks=marks,
                              weightage=float(f["weightage"] or 0), description=f["description"].strip()))
        db.session.commit()
        flash("Criterion added", "success")
    return redirect(url_for("admin.rubrics", exam_id=exam.id))

@admin_bp.route("/rubrics/<int:rubric_id>/edit", methods=["GET", "POST"])
def edit_rubric(rubric_id):
    rubric=db.get_or_404(Rubric, rubric_id)
    if request.method=="POST":
        f=request.form
        marks=int(f["max_marks"])
        if marks<=0 or rubric_total(rubric.exam, rubric.id)+marks>rubric.exam.max_marks:
            flash("Marks must be more than 0 and the total cannot go above "+str(rubric.exam.max_marks), "danger")
        else:
            rubric.criterion=f["criterion"].strip()
            rubric.max_marks=marks
            rubric.weightage=float(f["weightage"] or 0)
            rubric.description=f["description"].strip()
            db.session.commit()
            flash("Criterion updated", "success")
            return redirect(url_for("admin.rubrics", exam_id=rubric.exam_id))
    return render_template("admin/rubric_form.html", rubric=rubric)

@admin_bp.route("/rubrics/<int:rubric_id>/delete", methods=["POST"])
def delete_rubric(rubric_id):
    rubric=db.get_or_404(Rubric, rubric_id)
    exam_id=rubric.exam_id
    db.session.delete(rubric)
    db.session.commit()
    flash("Criterion deleted", "success")
    return redirect(url_for("admin.rubrics", exam_id=exam_id))

@admin_bp.route("/slots")
def slots():
    all_slots=Slot.query.order_by(Slot.date, Slot.start_time).all()
    return render_template("admin/slots.html", slots=all_slots)

@admin_bp.route("/slots/<int:slot_id>/examiner", methods=["GET", "POST"])
def change_examiner(slot_id):
    slot=db.get_or_404(Slot, slot_id)
    if request.method=="POST":
        new=db.session.get(ExaminerProfile, int(request.form["examiner_id"]))
        if new is None or new.status!="Approved":
            flash("Please choose an approved examiner", "danger")
        else:
            slot.examiner_id=new.id
            if new not in slot.exam.examiners:
                slot.exam.examiners.append(new)
            db.session.commit()
            flash("Examiner changed", "success")
            return redirect(url_for("admin.slots"))
    approved=ExaminerProfile.query.filter_by(status="Approved").all()
    return render_template("admin/change_examiner.html", slot=slot, approved=approved)


@admin_bp.route("/bookings")
def bookings():
    all_bookings=Booking.query.order_by(Booking.id.desc()).all()
    return render_template("admin/bookings.html", bookings=all_bookings)
@admin_bp.route("/bookings/<int:booking_id>/reschedule", methods=["GET", "POST"])
def reschedule(booking_id):
    booking=db.get_or_404(Booking, booking_id)
    if booking.status!="Booked":
        flash("Only a booked booking can be rescheduled", "danger")
        return redirect(url_for("admin.bookings"))
    choices=[]
    for s in booking.exam.slots:
        if s.id!=booking.slot_id and s.status=="Available" and s.available_seats>0:
            choices.append(s)

    if request.method=="POST":
        new_slot=db.session.get(Slot, int(request.form["slot_id"]))
        if new_slot not in choices:
            flash("Please choose a valid slot with a free seat", "danger")
        else:
            old_slot=booking.slot
            old_slot.available_seats=old_slot.available_seats+1
            old_slot.refresh_status()
            new_slot.available_seats=new_slot.available_seats-1
            new_slot.refresh_status()
            booking.slot_id=new_slot.id
            db.session.commit()
            flash("Booking rescheduled", "success")
            return redirect(url_for("admin.bookings"))
    return render_template("admin/reschedule.html", booking=booking, choices=choices)

@admin_bp.route("/students")
def students():
    return render_template("admin/students.html", students=StudentProfile.query.all())


@admin_bp.route("/search")
def search():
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
                           examiners=found_examiners, exams=found_exams, bookings=found_bookings)