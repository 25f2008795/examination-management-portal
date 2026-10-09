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

    @app.route("/")
    def home():
        return "EMP is running"   # temporary, replace with index.html later
    return app

app=create_app()

if __name__=="__main__":
    app.run(debug=True)