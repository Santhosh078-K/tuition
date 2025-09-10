# tuition-flask-project/blueprints/api.py
# This blueprint handles all API endpoints for the application.

from flask import Blueprint, request, jsonify, current_app, session, url_for
from flask_mail import Message
from bson import ObjectId
from datetime import datetime

api_bp = Blueprint('api_bp', __name__)

@api_bp.route('/api/students', methods=['GET'])
def get_students():
    """Retrieves all student records from the database."""
    mongo = current_app.mongo
    students = list(mongo.db.students.find())
    for student in students:
        student['_id'] = str(student['_id'])
        if 'enrollmentDate' in student and isinstance(student['enrollmentDate'], datetime):
            student['enrollmentDate'] = student['enrollmentDate'].isoformat()
    return jsonify(students)

@api_bp.route('/api/students', methods=['POST'])
def add_student():
    """Adds a new student record to the database."""
    mongo = current_app.mongo
    data = request.json
    name = data.get('name')
    email = data.get('email')
    course = data.get('course')
    password = data.get('password', 'defaultpassword') # Set a default or require it

    if not all([name, email, course]):
        return jsonify({'message': 'Please provide name, email, and course.'}), 400

    if mongo.db.students.find_one({'email': email}):
        return jsonify({'message': 'Student with this email already exists.'}), 409

    new_student = {
        'name': name,
        'email': email,
        'phone': data.get('phone'),
        'course': course,
        'enrollmentDate': datetime.now(),
        'password': password  # IMPORTANT: HASH THIS in a real application!
    }
    result = mongo.db.students.insert_one(new_student)
    new_student['_id'] = str(result.inserted_id)
    new_student['enrollmentDate'] = new_student['enrollmentDate'].isoformat()
    
    return jsonify(new_student), 201

@api_bp.route('/api/signup/student', methods=['POST'])
def student_signup_api():
    """API endpoint for student sign up."""
    mongo = current_app.mongo
    data = request.json
    name = data.get('name')
    email = data.get('email')
    password = data.get('password')
    course = data.get('course')

    if not all([name, email, password, course]):
        return jsonify({'success': False, 'message': 'All fields are required.'}), 400

    if mongo.db.students.find_one({'email': email}):
        return jsonify({'success': False, 'message': 'An account with this email already exists.'}), 409

    new_student = {
        'name': name,
        'email': email,
        'password': password,
        'course': course,
        'enrollmentDate': datetime.now()
    }
    mongo.db.students.insert_one(new_student)
    
    return jsonify({
        'success': True, 
        'message': 'Account created successfully. You can now log in.', 
        'redirect': url_for('student_bp.student_login_page')
    }), 201

@api_bp.route('/api/fees', methods=['POST'])
def add_fee_record():
    """Adds a new fee record for a student."""
    mongo = current_app.mongo
    data = request.json
    student_id = data.get('studentId')
    amount = data.get('amount')
    due_date_str = data.get('dueDate')
    status = data.get('status')
    notes = data.get('notes')

    if not all([student_id, amount, due_date_str, status]):
        return jsonify({'message': 'Missing required fee data.'}), 400
    
    try:
        new_fee_record = {
            'student_id': ObjectId(student_id),
            'amount': float(amount),
            'due_date': datetime.strptime(due_date_str, '%Y-%m-%d'),
            'status': status,
            'notes': notes,
            'created_at': datetime.now()
        }
        mongo.db.fees.insert_one(new_fee_record)
        return jsonify({'success': True, 'message': 'Fee record added.'}), 201
    except Exception as e:
        return jsonify({'message': f'Invalid data format: {e}'}), 400

@api_bp.route('/api/fees', methods=['GET'])
def get_fees():
    """Retrieves all fee records, populated with student names."""
    mongo = current_app.mongo
    fee_records = list(mongo.db.fees.find())
    
    student_ids = [record['student_id'] for record in fee_records]
    students = list(mongo.db.students.find({'_id': {'$in': student_ids}}))
    student_map = {str(student['_id']): student['name'] for student in students}

    for record in fee_records:
        record['_id'] = str(record['_id'])
        record['student_name'] = student_map.get(str(record['student_id']), 'Unknown')
        record['student_id'] = str(record['student_id'])
        record['due_date'] = record['due_date'].isoformat()
        record['created_at'] = record['created_at'].isoformat()
    
    return jsonify(fee_records)

@api_bp.route('/api/attendance', methods=['POST'])
def mark_attendance():
    """Marks attendance for a student."""
    mongo = current_app.mongo
    data = request.json
    student_id = data.get('studentId')
    date_str = data.get('date')
    status = data.get('status')
    remarks = data.get('remarks')

    if not all([student_id, date_str, status]):
        return jsonify({'message': 'Missing required attendance data.'}), 400

    try:
        student_obj_id = ObjectId(student_id)
        date_obj = datetime.strptime(date_str, '%Y-%m-%d')

        mongo.db.attendance.update_one(
            {'student_id': student_obj_id, 'date': date_obj},
            {'$set': {'status': status, 'remarks': remarks}},
            upsert=True
        )
        return jsonify({'success': True, 'message': 'Attendance marked.'}), 201
    except Exception as e:
        return jsonify({'message': f'Error marking attendance: {e}'}), 400

@api_bp.route('/api/student/data/<student_id>', methods=['GET'])
def get_student_data(student_id):
    """Fetches all data for a single student for their dashboard."""
    mongo = current_app.mongo
    s_id = ObjectId(student_id)

    fees = list(mongo.db.fees.find({'student_id': s_id}))
    attendance = list(mongo.db.attendance.find({'student_id': s_id}))
    marks = list(mongo.db.marks.find({'student_id': s_id}))

    for item in fees + attendance + marks:
        item['_id'] = str(item['_id'])
        item['student_id'] = str(item['student_id'])
        if 'date' in item:
            item['date'] = item['date'].isoformat()
        if 'due_date' in item:
            item['due_date'] = item['due_date'].isoformat()

    return jsonify({
        'fees': fees,
        'attendance': attendance,
        'marks': marks
    })

@api_bp.route('/api/instructor/marks', methods=['POST'])
def add_test_mark():
    """Adds a test mark for a student."""
    if session.get('user_role') != 'instructor':
        return jsonify({'message': 'Unauthorized access.'}), 403

    mongo = current_app.mongo
    data = request.json
    try:
        new_mark = {
            'student_id': ObjectId(data.get('studentId')),
            'subject': data.get('subject'),
            'marks': float(data.get('marks')),
            'date': datetime.now()
        }
        mongo.db.marks.insert_one(new_mark)
        return jsonify({'success': True, 'message': 'Mark added successfully.'}), 201
    except Exception as e:
        return jsonify({'message': f"Error adding mark: {e}"}), 400

@api_bp.route('/api/email/parent', methods=['POST'])
def email_parent():
    """Sends an email to a student's parent."""
    if session.get('user_role') != 'admin':
        return jsonify({'message': 'Unauthorized'}), 403

    mail = current_app.mail
    data = request.json
    student_id = data.get('studentId')
    subject = data.get('subject', 'Update from TuitionFlow')
    body = data.get('body', 'This is an update regarding your child.')
    
    # You would need to add a 'parent_email' field to your student documents
    student = current_app.mongo.db.students.find_one({'_id': ObjectId(student_id)})
    parent_email = student.get('parent_email')

    if not parent_email:
        return jsonify({'message': 'Parent email not found for this student.'}), 404

    try:
        msg = Message(subject, sender=current_app.config['MAIL_USERNAME'], recipients=[parent_email])
        msg.body = body
        mail.send(msg)
        return jsonify({'success': True, 'message': 'Email sent successfully.'}), 200
    except Exception as e:
        return jsonify({'message': f'Failed to send email: {e}'}), 500
