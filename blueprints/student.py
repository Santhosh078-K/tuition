# tuition-flask-project/blueprints/student.py
# This blueprint handles all student-related routes.

from flask import Blueprint, render_template, session, redirect, url_for, request, jsonify, current_app
from bson import ObjectId

student_bp = Blueprint('student_bp', __name__, template_folder='templates')

@student_bp.route('/')
def student_public_home():
    """Renders the public homepage."""
    return render_template('student_public_home.html')

@student_bp.route('/student-login')
def student_login_page():
    """Renders the student login page."""
    return render_template('student_login.html')

@student_bp.route('/student-signup')
def student_signup_page():
    """Renders the student signup page."""
    return render_template('student_signupage.html')

@student_bp.route('/student-dashboard')
def student_dashboard_page():
    """Renders the student dashboard, protected by a session check."""
    if 'user_role' not in session or session['user_role'] != 'student':
        return redirect(url_for('student_bp.student_login_page'))

    student_data = session.get('user_data')
    return render_template('student_dashboard.html', student=student_data)

@student_bp.route('/api/login/student', methods=['POST'])
def student_login_api():
    """API endpoint for student login."""
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')

    mongo = current_app.mongo
    student = mongo.db.students.find_one({'email': email})
    
    # IMPORTANT: In a real app, you would compare hashed passwords.
    if student and student.get('password') == password:
        session['user_role'] = 'student'
        session['user_data'] = {
            'name': student.get('name'),
            'email': student.get('email'),
            'id': str(student.get('_id')),
            'course': student.get('course'),
            'enrollmentDate': student.get('enrollmentDate').strftime('%Y-%m-%d')
        }
        return jsonify({'success': True, 'redirect': url_for('student_bp.student_dashboard_page')}), 200
    
    return jsonify({'success': False, 'message': 'Invalid email or password.'}), 401
