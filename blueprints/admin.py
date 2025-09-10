# tuition-flask-project/blueprints/admin.py
# This blueprint handles all admin-related routes.

import os
from datetime import datetime
from flask import Blueprint, render_template, session, redirect, url_for, request, jsonify, current_app
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from bson import ObjectId

admin_bp = Blueprint('admin_bp', __name__, template_folder='templates')

@admin_bp.route('/admin-login')
def admin_login_page():
    """Renders the admin login page."""
    return render_template('admin_login.html')

@admin_bp.route('/admin-dashboard')
def admin_dashboard_page():
    """Renders the admin dashboard, protected by a session check."""
    if 'user_role' not in session or session['user_role'] != 'admin':
        return redirect(url_for('admin_bp.admin_login_page'))
    return render_template('admin_dashboard.html')

@admin_bp.route('/api/login/admin', methods=['POST'])
def admin_login_api():
    """API endpoint for admin login."""
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    # In a real app, you'd query the database for the admin user
    # For this demo, we'll use a simple check.
    if username == 'admin' and password == 'password123':
        session['user_role'] = 'admin'
        session['user_data'] = {'name': 'Admin User', 'id': 'admin_user_id'}
        return jsonify({'success': True, 'redirect': url_for('admin_bp.admin_dashboard_page')}), 200
    
    return jsonify({'success': False, 'message': 'Invalid username or password.'}), 401

@admin_bp.route('/api/admin/generate-student-report', methods=['POST'])
def generate_student_report():
    """Generates a PDF report of all students and saves it."""
    if 'user_role' not in session or session['user_role'] != 'admin':
        return jsonify({'success': False, 'message': 'Unauthorized access.'}), 403

    mongo = current_app.mongo
    try:
        students = list(mongo.db.students.find())
        report_dir = os.path.join(current_app.root_path, 'reports')
        if not os.path.exists(report_dir):
            os.makedirs(report_dir)

        filename = f'student_report_{datetime.now().strftime("%Y%m%d%H%M%S")}.pdf'
        filepath = os.path.join(report_dir, filename)

        doc = SimpleDocTemplate(filepath, pagesize=letter)
        story = []
        styles = getSampleStyleSheet()

        story.append(Paragraph("Student Enrollment Report", styles['Title']))
        story.append(Spacer(1, 12))

        data = [['Name', 'Email', 'Course', 'Enrolled On']]
        for student in students:
            enrollment_date = student.get('enrollmentDate', datetime.now()).strftime('%Y-%m-%d')
            data.append([
                student.get('name', 'N/A'),
                student.get('email', 'N/A'),
                student.get('course', 'N/A'),
                enrollment_date
            ])

        table_style = TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ])
        
        table = Table(data)
        table.setStyle(table_style)
        story.append(table)
        doc.build(story)

        return jsonify({'success': True, 'message': f'Report generated: {filename}'}), 200

    except Exception as e:
        print(f"Error generating report: {e}")
        return jsonify({'success': False, 'message': 'An error occurred during report generation.'}), 500
