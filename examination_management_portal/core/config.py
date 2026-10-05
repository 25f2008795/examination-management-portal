import os
base_dir=os.path.dirname(os.path.dirname(os.path.abspath(__file__), ".."))
instance_dir=os.path.join(base_dir, "instance")
os.makedirs(instance_dir, exist_ok=True)

class Config:
    secret_key= os.environ.get("EMP_SECRET_KEY","change-this-secret-key")
    squlalchemy_database_uri ="sqlite:///"+os.path.join(instance_dir, "emp.db")
    sqlalchemy_track_modifications=False

    admin_name="admin"
    admin_email= "admin@emp.com"
    admin_password="abcdefgh"
    exam_types=["Viva","Practical","Project Demo","Assessment"]
    exam_statuses=["Draft","Slot Creation","Booking Open","Closed","Completed"]