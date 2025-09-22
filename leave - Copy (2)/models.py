from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

# Remove the Notification class definition from this file.
# Example:
# class Notification(db.Model):
#     id = db.Column(db.Integer, primary_key=True)
#     security_id = db.Column(db.Integer, db.ForeignKey('security.id'))
#     student_id = db.Column(db.Integer, db.ForeignKey('student.id'))
#     application_id = db.Column(db.Integer, db.ForeignKey('leave_application.id'))
#     message = db.Column(db.String(255))
#     timestamp = db.Column(db.DateTime, default=datetime.utcnow)
#     is_read = db.Column(db.Boolean, default=False)
#     movement_type = db.Column(db.String(3), nullable=False)

# (This file might be empty now if Notification was the only class here)
class Security(db.Model):
    __tablename__ = 'security'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    mobile_no = db.Column(db.String(15), nullable=False)
    photo_path = db.Column(db.String(255))

    def check_password(self, password):
        return check_password_hash(self.password, password)

    def set_password(self, password):
        self.password = generate_password_hash(password)

class Student(db.Model, UserMixin):
    __tablename__ = 'student'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    mobile_no = db.Column(db.String(15), nullable=False)
    photo_path = db.Column(db.String(255))

    def check_password(self, password):
        return check_password_hash(self.password, password)

    def set_password(self, password):
        self.password = generate_password_hash(password)