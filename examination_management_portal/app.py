from flask import Flask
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
    return app

app=create_app()

if __name__=="__main__":
    app.run(debug=True)