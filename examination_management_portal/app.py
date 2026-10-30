from flask import Flask, render_template
from core.config import Config
from core.extensions import db, login_manager
from core.seed import init_db


def create_app():
    app=Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)
    login_manager.init_app(app)
    init_db(app)

    from routes.auth import auth_bp
    app.register_blueprint(auth_bp)

    from routes.admin import admin_bp
    app.register_blueprint(admin_bp)

    from routes.examiner import examiner_bp
    app.register_blueprint(examiner_bp)

    from routes.student import student_bp
    app.register_blueprint(student_bp)

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    return app


app=create_app()

if __name__=="__main__":
    app.run(debug=True)