# tuition-flask-project/blueprints/instructor.py
# This blueprint handles all instructor-related routes.

from flask import Blueprint, render_template, session, redirect, url_for, request, jsonify, current_app
from bson import ObjectId

instructor_bp = Blueprint('instructor_bp', __name__, template_folder='templates')

@instructor_bp.route('/instructor-login')
def instructor_login_page():
    """Renders the instructor login page."""
    return render_template('instructor_login.html')

@instructor_bp.route('/instructor-dashboard')
def instructor_dashboard_page():
    """Renders the instructor dashboard, protected by a session check."""
    if 'user_role' not in session or session['user_role'] != 'instructor':
        return redirect(url_for('instructor_bp.instructor_login_page'))
    
    instructor_data = session.get('user_data')
    return render_template('instructor_dashboard.html', instructor=instructor_data)

@instructor_bp.route('/api/login/instructor', methods=['POST'])
def instructor_login_api():
    """API endpoint for instructor login."""
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')
    
    mongo = current_app.mongo
    instructor = mongo.db.instructors.find_one({'email': email})

    # IMPORTANT: In a real app, compare hashed passwords!
    if instructor and instructor.get('password') == password:
        session['user_role'] = 'instructor'
        # Prepare instructor data for the session
        session['user_data'] = {
            'name': instructor.get('name'),
            'email': instructor.get('email'),
            'id': str(instructor.get('_id'))
        }
        return jsonify({'success': True, 'redirect': url_for('instructor_bp.instructor_dashboard_page')}), 200
    
    return jsonify({'success': False, 'message': 'Invalid email or password.'}), 401
