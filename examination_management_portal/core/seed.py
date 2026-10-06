from core.extensions import db
from core.models import User


def init_db(app):
    with app.app_context():
        db.create_all()
        if not User.query.filter_by(role="admin").first():
            a=User(name="Admin", email=app.config["ADMIN_EMAIL"], role="admin")
            a.set_password(app.config["ADMIN_PASSWORD"])
            db.session.add(a)
            db.session.commit()