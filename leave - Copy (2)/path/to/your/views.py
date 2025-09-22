@security.route('/dashboard')
def security_dashboard():
    # Get the logged-in security's info
    security = Security.query.get(session['security_id'])  # Adjust based on your auth system
    approved_applications = get_approved_applications()  # Your function to get applications
    
    return render_template('security/security_dashboard.html', 
                         security=security,
                         approved_applications=approved_applications)