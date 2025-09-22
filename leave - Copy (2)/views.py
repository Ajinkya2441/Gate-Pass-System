@security.route('/check_out/<int:id>', methods=['POST'])
def check_out(id):
    application = LeaveApplication.query.get_or_404(id)
    application.checked_out = True
    application.checked_out_time = datetime.utcnow()
    
    # Create notification
    notification = Notification(
        security_id=current_user.id,
        student_id=application.student_id,
        application_id=application.id,
        message=f"Student {application.student.name} checked OUT at {application.checked_out_time}"
    )
    db.session.add(notification)
    db.session.commit()
    
    return redirect(url_for('security.security_dashboard'))

@security.route('/check_in/<int:id>', methods=['POST'])
def check_in(id):
    application = LeaveApplication.query.get_or_404(id)
    application.checked_in = True
    application.checked_in_time = datetime.utcnow()
    
    # Create notification
    notification = Notification(
        security_id=current_user.id,
        student_id=application.student_id,
        application_id=application.id,
        message=f"Student {application.student.name} checked IN at {application.checked_in_time}"
    )
    db.session.add(notification)
    db.session.commit()
    
    return redirect(url_for('security.security_dashboard'))