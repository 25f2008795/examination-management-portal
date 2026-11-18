import os
BASE=os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.makedirs(os.path.join(BASE, "instance"), exist_ok=True)
class Config:
    SECRET_KEY="change-me"
    SQLALCHEMY_DATABASE_URI="sqlite:///"+os.path.join(BASE, "instance", "emp.db")
    ADMIN_EMAIL="mad1@gmail.com"
    ADMIN_PASSWORD="project@123"