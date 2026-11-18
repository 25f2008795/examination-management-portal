from flask import abort, redirect, url_for
from flask_login import current_user
from core.models import ExaminerProfile
def check_role(role):
    if not current_user.is_authenticated:
        return redirect(url_for("auth.login"))
    if current_user.role!=role:
        abort(403)
    if role=="examiner":
        profile=ExaminerProfile.query.filter_by(user_id=current_user.id).first()
        if profile is None or profile.status!="Approved":
            return redirect(url_for("auth.pending"))
    return None