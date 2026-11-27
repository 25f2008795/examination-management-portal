from core.extensions import db
from core.models import User
def init_db(app):
    with app.app_context():
        db.create_all()
        admin=User.query.filter_by(role="admin").first()
        if not admin:
            a=User(name="Admin", email=app.config["ADMIN_EMAIL"], role="admin")
            a.set_password(app.config["ADMIN_PASSWORD"])
            db.session.add(a)
            db.session.commit()
            return

        updated=False
        if admin.email!=app.config["ADMIN_EMAIL"]:
            email_owner=User.query.filter_by(email=app.config["ADMIN_EMAIL"]).first()
            if email_owner and email_owner.id!=admin.id:
                raise ValueError("Configured admin email is already in use by another account")
            admin.email=app.config["ADMIN_EMAIL"]
            updated=True
        if not admin.check_password(app.config["ADMIN_PASSWORD"]):
            admin.set_password(app.config["ADMIN_PASSWORD"])
            updated=True
        if updated:
            db.session.commit()