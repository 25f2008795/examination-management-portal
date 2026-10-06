from datetime import datetime, date
from flask_login import UserMixin
from sqlalchemy import Index, text
from werkzeug.security import generate_password_hash, check_password_hash
from core.extensions import db, login_manager


class User(UserMixin, db.Model):
    id=db.Column(db.Integer, primary_key=True)
    name=db.Column(db.String(100), nullable=False)
    email=db.Column(db.String(120), unique=True, nullable=False)
    password_hash=db.Column(db.String(255), nullable=False)
    role=db.Column(db.String(20), nullable=False)  # admin / examiner / student
    active=db.Column(db.Boolean, default=True)

    def set_password(self, pw):
        self.password_hash=generate_password_hash(pw)

    def check_password(self, pw):
        return check_password_hash(self.password_hash, pw)

    @property
    def is_active(self):
        return self.active


@login_manager.user_loader
def load_user(uid):
    return db.session.get(User, int(uid))


class ExaminerProfile(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    user_id=db.Column(db.Integer, db.ForeignKey("user.id"), unique=True)
    contact=db.Column(db.String(20))
    department=db.Column(db.String(100))
    status=db.Column(db.String(20), default="Pending")  # Pending / Approved / Deactivated
    user=db.relationship("User")
    slots=db.relationship("Slot", backref="examiner")


class StudentProfile(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    user_id=db.Column(db.Integer, db.ForeignKey("user.id"), unique=True)
    roll_no=db.Column(db.String(30), unique=True)
    contact=db.Column(db.String(20))
    user=db.relationship("User")
    bookings=db.relationship("Booking", backref="student")


class Course(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    code=db.Column(db.String(20), unique=True, nullable=False)
    name=db.Column(db.String(150), nullable=False)
    description=db.Column(db.Text)
    status=db.Column(db.String(20), default="Active")
    exams=db.relationship("Examination", backref="course")


exam_examiners=db.Table("exam_examiners",
    db.Column("exam_id", db.Integer, db.ForeignKey("examination.id"), primary_key=True),
    db.Column("examiner_id", db.Integer, db.ForeignKey("examiner_profile.id"), primary_key=True))


class Examination(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    course_id=db.Column(db.Integer, db.ForeignKey("course.id"), nullable=False)
    name=db.Column(db.String(150), nullable=False)
    exam_type=db.Column(db.String(30))  # Viva / Practical / Project Demo / Assessment
    duration=db.Column(db.Integer)  # minutes
    max_marks=db.Column(db.Integer)
    slot_creation_start=db.Column(db.Date)
    slot_creation_end=db.Column(db.Date)
    booking_start=db.Column(db.Date)
    booking_end=db.Column(db.Date)
    status=db.Column(db.String(20), default="Draft")  # Draft / Slot Creation / Booking Open / Closed / Completed
    results_published=db.Column(db.Boolean, default=False)

    rubrics=db.relationship("Rubric", backref="exam", cascade="all, delete-orphan")
    slots=db.relationship("Slot", backref="exam", cascade="all, delete-orphan")
    bookings=db.relationship("Booking", backref="exam")
    examiners=db.relationship("ExaminerProfile", secondary=exam_examiners, backref="exams")

    def _open(self, status, start, end):
        return self.status==status and bool(start and end and start<=date.today()<=end)

    @property
    def slot_creation_open(self):
        return self._open("Slot Creation", self.slot_creation_start, self.slot_creation_end)

    @property
    def booking_open(self):
        return self._open("Booking Open", self.booking_start, self.booking_end)

    @property
    def booking_started(self):
        return self.status in ("Booking Open", "Closed", "Completed")


class Rubric(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    exam_id=db.Column(db.Integer, db.ForeignKey("examination.id"), nullable=False)
    criterion=db.Column(db.String(150), nullable=False)
    max_marks=db.Column(db.Integer, nullable=False)
    weightage=db.Column(db.Float, default=0)
    description=db.Column(db.Text)


class Slot(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    exam_id=db.Column(db.Integer, db.ForeignKey("examination.id"), nullable=False)
    examiner_id=db.Column(db.Integer, db.ForeignKey("examiner_profile.id"), nullable=False)
    date=db.Column(db.Date, nullable=False)
    start_time=db.Column(db.Time, nullable=False)
    end_time=db.Column(db.Time, nullable=False)
    capacity=db.Column(db.Integer, default=1)
    available_seats=db.Column(db.Integer, default=1)
    status=db.Column(db.String(20), default="Available")  # Available / Full / Cancelled / Completed
    bookings=db.relationship("Booking", backref="slot")

    def refresh_status(self):
        if self.status not in ("Cancelled", "Completed"):
            self.status="Full" if self.available_seats<=0 else "Available"


class Booking(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    student_id=db.Column(db.Integer, db.ForeignKey("student_profile.id"), nullable=False)
    slot_id=db.Column(db.Integer, db.ForeignKey("slot.id"), nullable=False)
    exam_id=db.Column(db.Integer, db.ForeignKey("examination.id"), nullable=False)
    booking_date=db.Column(db.DateTime, default=datetime.utcnow)
    status=db.Column(db.String(20), default="Booked")  # Booked / Cancelled / Completed
    evaluation=db.relationship("Evaluation", backref="booking", uselist=False,
                               cascade="all, delete-orphan")

    # one active booking per student per exam
    __table_args__=(Index("uq_active_booking", "student_id", "exam_id", unique=True,
                          sqlite_where=text("status != 'Cancelled'")),)


class Evaluation(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    booking_id=db.Column(db.Integer, db.ForeignKey("booking.id"), unique=True, nullable=False)
    total_marks=db.Column(db.Float, default=0)
    remarks=db.Column(db.Text)
    status=db.Column(db.String(20), default="Pending")  # Pending / Submitted
    scores=db.relationship("EvaluationScore", backref="evaluation", cascade="all, delete-orphan")


class EvaluationScore(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    evaluation_id=db.Column(db.Integer, db.ForeignKey("evaluation.id"), nullable=False)
    rubric_id=db.Column(db.Integer, db.ForeignKey("rubric.id"), nullable=False)
    marks=db.Column(db.Float, default=0)
    rubric=db.relationship("Rubric")