from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
from config import Config
from datetime import datetime  # Add this import at the top
from datetime import date, timedelta
import pytz
# from models import Notification # Add this import

app = Flask(__name__)
app.config.from_object(Config)
db = SQLAlchemy(app)
migrate = Migrate(app, db)  # Add this line

# Define Models
class Student(db.Model):
    __tablename__ = 'students'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    college_id = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    branch = db.Column(db.String(3), nullable=False)
    is_hostel = db.Column(db.Boolean, nullable=False)
    mobile_no = db.Column(db.String(15), nullable=False)
    photo_path = db.Column(db.String(255))  # हा कॉलम जोडा
    applications = db.relationship('LeaveApplication', backref='student', lazy=True)

class Admin(db.Model):
    __tablename__ = 'admins'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    admin_id = db.Column(db.String(20), unique=True, nullable=False, name='admin_id_unique')
    mobile_no = db.Column(db.String(15), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    photo_path = db.Column(db.String(255))  # Adding photo field

class Security(db.Model):
    __tablename__ = 'security'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    mobile_no = db.Column(db.String(15), nullable=False)
    photo_path = db.Column(db.String(255))  # Adding photo field

class LeaveApplication(db.Model):
    __tablename__ = 'leave_applications'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    reason = db.Column(db.Text, nullable=False)
    media_path = db.Column(db.String(255))
    going_date = db.Column(db.Date, nullable=False)
    return_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(10), default='pending')
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    note = db.Column(db.Text)
    checked_out = db.Column(db.Boolean, default=False)  # <-- Add this
    checked_in = db.Column(db.Boolean, default=False)   # <-- Add this
    checked_out_time = db.Column(db.DateTime)  # Add this line
    checked_in_time = db.Column(db.DateTime)   # Add this line
    movements = db.relationship('StudentMovement', backref='application', lazy=True)

    def get_late_days(self):
        if self.checked_in_time and self.return_date:
            checked_in_date = self.checked_in_time.date()
            if checked_in_date > self.return_date:
                return (checked_in_date - self.return_date).days
        return 0

    def get_late_dates(self):
        if self.checked_in_time and self.return_date:
            checked_in_date = self.checked_in_time.date()
            if checked_in_date > self.return_date:
                return [self.return_date + timedelta(days=i) for i in range(1, (checked_in_date - self.return_date).days + 1)]
        return []

class StudentMovement(db.Model):
    __tablename__ = 'student_movements'
    id = db.Column(db.Integer, primary_key=True)
    leave_application_id = db.Column(db.Integer, db.ForeignKey('leave_applications.id'), nullable=False)
    movement_type = db.Column(db.String(3), nullable=False)
    timestamp = db.Column(db.DateTime, server_default=db.func.now())

class AdminNotification(db.Model):
    __tablename__ = 'admin_notifications'
    id = db.Column(db.Integer, primary_key=True)
    message = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    is_read = db.Column(db.Boolean, default=False)
    movement_type = db.Column(db.String(3), nullable=False)  # Add this line

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/student/login', methods=['GET', 'POST'])
def student_login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        student = Student.query.filter_by(email=email).first()
        
        if student and check_password_hash(student.password, password):
            session['student_id'] = student.id
            return redirect(url_for('student_dashboard'))
        flash('Invalid credentials')
    return render_template('student/student_login.html')

@app.route('/student/dashboard')
def student_dashboard():
    if 'student_id' not in session:
        return redirect(url_for('student_login'))
    
    student = Student.query.get(session['student_id'])
    india_time = datetime.now(pytz.timezone("Asia/Kolkata"))
    today = india_time.date()

    # All leave applications for the student
    leave_applications = LeaveApplication.query \
        .filter_by(student_id=session['student_id']) \
        .order_by(LeaveApplication.created_at.desc()) \
        .all()
    # Only today's approved leave applications for the student
    approved_applications = LeaveApplication.query \
        .filter_by(student_id=session['student_id'], status='approved') \
        .filter(LeaveApplication.going_date <= today, LeaveApplication.return_date >= today) \
        .order_by(LeaveApplication.created_at.desc()) \
        .all()
    return render_template('student/student_dashboard.html', 
        student=student, 
        leave_applications=leave_applications, 
        approved_applications=approved_applications, 
        india_time=india_time)

@app.route('/student/apply-leave', methods=['GET', 'POST'])
def apply_leave():
    if 'student_id' not in session:
        return redirect(url_for('student_login'))
    
    if request.method == 'POST':
        reason = request.form['reason']
        # Convert string dates to Python date objects
        going_date = datetime.strptime(request.form['going_date'], '%Y-%m-%d').date()
        return_date = datetime.strptime(request.form['return_date'], '%Y-%m-%d').date()
        
        file = request.files['media']
        if file:
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            media_path = filename
        else:
            media_path = None
        
        application = LeaveApplication(
            student_id=session['student_id'],
            reason=reason,
            media_path=media_path,
            going_date=going_date,
            return_date=return_date
        )
        db.session.add(application)
        db.session.commit()
        
        # Create movement record
        movement = StudentMovement(
            leave_application_id=application.id, # 'id' ऐवजी 'application.id' वापरा
            movement_type='OUT'  # Set as OUT when applying leave
        )
        db.session.add(movement)
        db.session.commit()
        
        flash('Leave application submitted successfully')
        return redirect(url_for('student_dashboard'))
    
    return render_template('student/leave_application.html')

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        admin = Admin.query.filter_by(email=email).first()
        
        if admin and check_password_hash(admin.password, password):
            session['admin_id'] = admin.id
            return redirect(url_for('admin_dashboard'))
        flash('Invalid credentials')
    return render_template('admin/admin_login.html')

@app.route('/admin/dashboard')
def admin_dashboard():
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))

    admin = Admin.query.get(session['admin_id'])
    india_time = datetime.now(pytz.timezone("Asia/Kolkata"))
    today = india_time.date()

    # Use AdminNotification here
    in_notifications = AdminNotification.query.filter_by(movement_type='IN')\
                                             .order_by(AdminNotification.created_at.desc()).all()
    out_notifications = AdminNotification.query.filter_by(movement_type='OUT')\
                                              .order_by(AdminNotification.created_at.desc()).all()

    # Fetch pending leave applications along with student information
    pending_applications = db.session.query(LeaveApplication, Student)\
        .join(Student, LeaveApplication.student_id == Student.id)\
        .filter(LeaveApplication.status == 'pending')\
        .order_by(LeaveApplication.created_at.desc())\
        .all()

    # Fetch only today's approved leave applications for check-in/check-out status
    approved_applications = db.session.query(LeaveApplication, Student)\
        .join(Student, LeaveApplication.student_id == Student.id)\
        .filter(LeaveApplication.status == 'approved')\
        .filter(LeaveApplication.going_date <= today, LeaveApplication.return_date >= today)\
        .order_by(LeaveApplication.created_at.desc())\
        .all()

    return render_template('admin/admin_dashboard.html',
                         admin=admin,
                         india_time=india_time,
                         in_notifications=in_notifications,
                         out_notifications=out_notifications,
                         pending_applications=pending_applications,
                         approved_applications=approved_applications)

@app.route('/security/dashboard')
def security_dashboard():
    if 'security_id' not in session:
        return redirect(url_for('security_login'))
    
    security = Security.query.get(session['security_id'])
    applications = db.session.query(LeaveApplication, Student)\
        .join(Student)\
        .filter(LeaveApplication.status == 'approved')\
        .order_by(LeaveApplication.created_at.desc())\
        .all()
    
    return render_template('security/security_dashboard.html', 
                         security=security,
                         applications=applications)

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        college_id = request.form['college_id']
        name = request.form['name']
        branch = request.form['branch']
        is_hostel = request.form['is_hostel'] == 'yes'
        mobile_no = request.form['mobile_no']
        
        # Handle photo upload
        photo = request.files['photo']
        if photo:
            filename = secure_filename(f"{college_id}_{photo.filename}")
            photo.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            photo_path = filename
        else:
            photo_path = None

        # Check if email or college_id already exists
        if Student.query.filter_by(email=email).first():
            flash('Email already registered')
            return render_template('student/signup.html')
        if Student.query.filter_by(college_id=college_id).first():
            flash('College ID already registered')
            return render_template('student/signup.html')

        # Create new student
        student = Student(
            email=email,
            password=generate_password_hash(password),
            college_id=college_id,
            name=name,
            branch=branch,
            is_hostel=is_hostel,
            mobile_no=mobile_no,
            photo_path=photo_path  # Add this line
        )
        db.session.add(student)
        db.session.commit()

        flash('Registration successful! Please login.')
        return redirect(url_for('student_login'))

    return render_template('student/signup.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully.')
    return redirect(url_for('index'))  # Changed from student_login to index

@app.route('/admin/signup', methods=['GET', 'POST'])
def admin_signup():
    if request.method == 'POST':
        secret_key = request.form['secret_key']
        email = request.form['email']
        password = request.form['password']
        admin_id = request.form['admin_id']
        mobile_no = request.form['mobile_no']
        name = request.form['name']  # Ensure this line is added

        if secret_key != 'BaapAdmin':
            flash('Invalid secret key')
            return render_template('admin/admin_signup.html')

        if Admin.query.filter_by(email=email).first():
            flash('Email already registered')
            return render_template('admin/admin_signup.html')

        admin = Admin(
            email=email,
            password=generate_password_hash(password),
            admin_id=admin_id,
            mobile_no=mobile_no,
            name=name  # Ensure this line is added
        )
        db.session.add(admin)
        db.session.commit()

        flash('Admin registration successful! Please login.')
        return redirect(url_for('admin_login'))

    return render_template('admin/admin_signup.html')

# Add this route after admin_dashboard
@app.route('/admin/application/<int:id>/<string:status>', methods=['POST'])
def update_application_status(id, status):
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
    
    application = LeaveApplication.query.get_or_404(id)
    note = request.form.get('note')  # admin ने दिलेली note घ्या
    if status in ['approved', 'rejected']:
        application.status = status
        application.note = note  # note साठवा
        db.session.commit()
        flash(f'Application {status} successfully')
    return redirect(url_for('admin_dashboard'))

# # Add this new route # हा मार्ग काढलेला आहे
# @app.route('/admin/application-history') # हा मार्ग काढलेला आहे
# def admin_application_history(): # हे फंक्शन काढलेले आहे
#     if 'admin_id' not in session:
#         return redirect(url_for('admin_login'))
#
#     history_applications = db.session.query(LeaveApplication, Student)\
#         .join(Student)\
#         .filter(LeaveApplication.status.in_(['approved', 'rejected']))\
#         .order_by(LeaveApplication.created_at.desc())\
#         .all()
#
#     return render_template('admin/application_history.html', applications=history_applications)

@app.route('/admin/leave-history') # कमेंट काढली
def admin_leave_history(): # कमेंट काढली
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
    india_time = datetime.now(pytz.timezone("Asia/Kolkata"))

    # Fetch all IN notifications
    in_notifications = AdminNotification.query.filter(
        AdminNotification.message.like('%is IN%')
    ).order_by(AdminNotification.created_at.desc()).all()

    # Fetch all OUT notifications
    out_notifications = AdminNotification.query.filter(
        AdminNotification.message.like('%is OUT%')
    ).order_by(AdminNotification.created_at.desc()).all()

    return render_template('admin/admin_leave_history.html',
                           in_notifications=in_notifications,
                           out_notifications=out_notifications,
                           india_time=india_time)

@app.route('/security/signup', methods=['GET', 'POST'])
def security_signup():
    if request.method == 'POST':
        secret_key = request.form['secret_key']
        if secret_key != 'BaapSecurity':
            flash('Invalid secret key')
            return redirect(url_for('security_signup'))
        name = request.form['name']
        email = request.form['email']
        mobile_no = request.form['mobile_no']  # Update this line to match the form field name
        password = request.form['password']
        
        try:
            if Security.query.filter_by(email=email).first():
                flash('Email already registered')
                return redirect(url_for('security_signup'))
            
            security = Security(
                name=name,
                email=email,
                mobile_no=mobile_no,  # Ensure this matches the form field name
                password=generate_password_hash(password)
            )
            
            db.session.add(security)
            db.session.commit()
            flash('Registration successful! Please login.')
            return redirect(url_for('security_login'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Registration failed: {str(e)}')
            return redirect(url_for('security_signup'))
    
    return render_template('security/security_signup.html')

@app.route('/security/update-movement/<int:id>', methods=['POST'])
def update_movement(id):
    if 'security_id' not in session:
        return redirect(url_for('security_login'))

    movement_type = request.form['movement']
    # StudentMovement object creation
    movement = StudentMovement(
        leave_application_id=id,
        movement_type=movement_type.upper()
    )
    db.session.add(movement)
    application = LeaveApplication.query.get(id)
    if movement_type.lower() == 'out':
        application.checked_out = True
        application.checked_out_time = datetime.now(pytz.timezone("Asia/Kolkata"))
    elif movement_type.lower() == 'in':
        application.checked_in = True
        application.checked_in_time = datetime.now(pytz.timezone("Asia/Kolkata"))

    # Use AdminNotification here
    student = Student.query.get(application.student_id)
    message = f"{student.name} ({student.college_id}) is {movement_type.upper()}."
    notification = AdminNotification( # Use AdminNotification
        message=message,
        movement_type=movement_type.upper()
    )
    db.session.add(notification)

    # Commit both movement and notification
    db.session.commit()

    flash(f'Student successfully checked {movement_type}')
    return redirect(url_for('security_dashboard'))

@app.route('/security/login', methods=['GET', 'POST'])
def security_login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        security = Security.query.filter_by(email=email).first()
        
        if security and check_password_hash(security.password, password):
            session['security_id'] = security.id
            return redirect(url_for('security_dashboard'))
        flash('Invalid credentials')
    return render_template('security/security_login.html')

@app.route('/security/edit-profile', methods=['GET', 'POST'])
def security_edit_profile():
    if 'security_id' not in session:
        return redirect(url_for('security_login'))
    
    security = Security.query.get(session['security_id'])
    
    if request.method == 'POST':
        # Verify current password if attempting to change password or email
        current_password = request.form.get('current_password')
        if current_password:
            if not security.check_password(current_password):
                flash('Current password is incorrect')
                return redirect(url_for('security_edit_profile'))
            
            # Handle password change if new password is provided
            new_password = request.form.get('new_password')
            confirm_password = request.form.get('confirm_password')
            if new_password:
                if new_password != confirm_password:
                    flash('New passwords do not match')
                    return redirect(url_for('security_edit_profile'))
                security.set_password(new_password)

        # Update other fields
        security.name = request.form['name']
        security.mobile_no = request.form['mobile_no']
        security.email = request.form['email']
        
        # Handle photo upload
        photo = request.files.get('photo')
        if photo and photo.filename:
            filename = secure_filename(f"security_{security.id}_{photo.filename}")
            photo_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            photo.save(photo_path)
            security.photo_path = filename
            
        db.session.commit()
        flash('Profile updated successfully')
        return redirect(url_for('security_dashboard'))
    
    return render_template('security/edit_profile.html', security=security)

# Example usage:
india_time = datetime.now(pytz.timezone("Asia/Kolkata"))
@app.route('/check_out/<int:id>', methods=['POST'])
def check_out(id):
    if 'security_id' not in session:
        return redirect(url_for('security_login'))
    
    application = LeaveApplication.query.get_or_404(id)
    application.checked_out = True
    application.checked_out_time = datetime.now(pytz.timezone("Asia/Kolkata"))
    db.session.commit()
    
    flash('Checked out successfully.')
    return redirect(url_for('security_dashboard'))

@app.route('/check_in/<int:id>', methods=['POST'])
def check_in(id):
    if 'security_id' not in session:
        return redirect(url_for('security_login'))
    
    application = LeaveApplication.query.get_or_404(id)
    application.checked_in = True
    application.checked_in_time = datetime.now(pytz.timezone("Asia/Kolkata"))
    db.session.commit()
    flash('Checked in successfully.')
    return redirect(url_for('security_dashboard'))
    
    return render_template('security/edit_profile.html', security=security)

# Example usage:
india_time = datetime.now(pytz.timezone("Asia/Kolkata"))
@app.route('/admin/edit-profile', methods=['GET', 'POST'])
def admin_edit_profile():
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
    
    admin = Admin.query.get(session['admin_id'])
    
    if request.method == 'POST':
        # Verify current password before making any changes
        current_password = request.form.get('current_password')
        if not current_password or not check_password_hash(admin.password, current_password):
            flash('Current password is required and must be correct to make changes')
            return render_template('admin/edit_profile.html', admin=admin)
        
        # Handle password change if new password is provided
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        if new_password:
            if new_password != confirm_password:
                flash('New passwords do not match')
                return render_template('admin/edit_profile.html', admin=admin)
            admin.password = generate_password_hash(new_password)
        
        # Update basic information
        admin.name = request.form['name']
        admin.email = request.form['email']
        admin.admin_id = request.form['admin_id']
        admin.mobile_no = request.form['mobile_no']
        
        # Handle profile photo upload
        photo = request.files.get('photo')
        if photo and photo.filename:
            # Delete old photo if it exists
            if admin.photo_path:
                old_photo_path = os.path.join(app.config['UPLOAD_FOLDER'], admin.photo_path)
                if os.path.exists(old_photo_path):
                    os.remove(old_photo_path)
            
            # Save new photo
            filename = secure_filename(f"{admin.admin_id}_{photo.filename}")
            photo.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            admin.photo_path = filename
            
        db.session.commit()
        flash('Profile updated successfully')
        return redirect(url_for('admin_dashboard'))
    
    return render_template('admin/edit_profile.html', admin=admin)

@app.route('/student/edit-profile', methods=['GET', 'POST'])
def student_edit_profile():
    if 'student_id' not in session:
        return redirect(url_for('student_login'))
    
    student = Student.query.get(session['student_id'])
    
    if request.method == 'POST':
        student.name = request.form['name']
        student.mobile_no = request.form['mobile_no']
        
        photo = request.files.get('photo')
        if photo:
            filename = secure_filename(f"{student.college_id}_{photo.filename}")
            photo.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            student.photo_path = filename
            
        db.session.commit()
        flash('Profile updated successfully')
        return redirect(url_for('student_dashboard'))
    
    return render_template('student/edit_profile.html', student=student)

@app.route('/student/leave-history')
def student_leave_history():
    if 'student_id' not in session:
        return redirect(url_for('student_login'))
    student = Student.query.get(session['student_id'])
    india_time = datetime.now(pytz.timezone("Asia/Kolkata"))
    # Fetch all approved applications for the student (history)
    history_applications = LeaveApplication.query \
        .filter_by(student_id=session['student_id'], status='approved') \
        .order_by(LeaveApplication.created_at.desc()) \
        .all()
    return render_template('student/student_leave_history.html', student=student, history_applications=history_applications, india_time=india_time)

if __name__ == '__main__':
    # Remove db.create_all() if using Flask-Migrate
    # with app.app_context():
    #     db.create_all() # Usually handled by migrations (flask db upgrade)
    app.run(debug=True)