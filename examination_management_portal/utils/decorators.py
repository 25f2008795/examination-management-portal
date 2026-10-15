from flask import abort, redirect, url_for
from flask_login import current_user
from core.models import ExaminerProfile


def check_role(role):
    # 1. not logged in -> go to login page
    if not current_user.is_authenticated:
        return redirect(url_for("auth.login"))

    # 2. logged in but wrong role -> show "403 Forbidden"
    if current_user.role!=role:
        abort(403)

    # 3. examiners must be approved by the admin first
    if role=="examiner":
        profile=ExaminerProfile.query.filter_by(user_id=current_user.id).first()
        if profile is None or profile.status!="Approved":
            return redirect(url_for("auth.pending"))

    # everything is fine
    return None