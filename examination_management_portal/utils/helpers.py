from datetime import date
from sqlalchemy.exc import IntegrityError
from core.extensions import db
from core.models import Booking


def book_slot(student, slot):
    exam=slot.exam
    if not exam.booking_open:
        return "Booking is not open for this examination"

    if slot.status!="Available" or slot.available_seats<=0:
        return "This slot is full"

    if slot.date<date.today():
        return "This slot date has already passed"

    for b in student.bookings:
        if b.exam_id==exam.id and b.status!="Cancelled":
            return "You have already booked this examination"

    booking=Booking(student_id=student.id, slot_id=slot.id, exam_id=exam.id)
    slot.available_seats=slot.available_seats-1
    slot.refresh_status()
    db.session.add(booking)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return "You have already booked this examination"
    return None


def cancel_booking(booking):
    if booking.status!="Booked":
        return "This booking cannot be cancelled"

    if booking.slot.date<date.today():
        return "Past bookings cannot be cancelled"

    booking.status="Cancelled"
    booking.slot.available_seats=booking.slot.available_seats+1
    booking.slot.refresh_status()
    db.session.commit()
    return None