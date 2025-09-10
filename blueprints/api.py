# blueprints/api.py - Complete API Blueprint with All Functionality
from flask import Blueprint, request, jsonify, current_app, session, url_for
from flask_mail import Message
from bson import ObjectId
from datetime import datetime, timedelta
import json
from werkzeug.security import generate_password_hash, check_password_hash

api_bp = Blueprint('api_bp', __name__)

# ==================== STUDENT ENDPOINTS ====================

@api_bp.route('/api/students', methods=['GET'])
def get_students():
    """Retrieves all student records from the database."""
    try:
        mongo = current_app.mongo
        students = list(mongo.db.students.find())
        for student in students:
            student['_id'] = str(student['_id'])
            if 'enrollmentDate' in student:
                if isinstance(student['enrollmentDate'], datetime):
                    student['enrollmentDate'] = student['enrollmentDate'].isoformat()
        return jsonify(students), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/api/students', methods=['POST'])
def add_student():
    """Adds a new student record to the database."""
    try:
        mongo = current_app.mongo
        data = request.json
        name = data.get('name')
        email = data.get('email')
        course = data.get('course')
        phone = data.get('phone')
        password = data.get('password', 'defaultpassword')

        if not all([name, email, course]):
            return jsonify({'message': 'Please provide name, email, and course.'}), 400

        if mongo.db.students.find_one({'email': email}):
            return jsonify({'message': 'Student with this email already exists.'}), 409

        new_student = {
            'name': name,
            'email': email,
            'phone': phone,
            'course': course,
            'password': password,  # In production, hash this!
            'parent_email': data.get('parent_email'),
            'enrollmentDate': datetime.now()
        }
        result = mongo.db.students.insert_one(new_student)
        new_student['_id'] = str(result.inserted_id)
        new_student['enrollmentDate'] = new_student['enrollmentDate'].isoformat()
        
        return jsonify(new_student), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/api/students/<student_id>', methods=['PUT'])
def update_student(student_id):
    """Updates a student record."""
    try:
        mongo = current_app.mongo
        data = request.json
        
        update_data = {}
        if 'name' in data:
            update_data['name'] = data['name']
        if 'email' in data:
            update_data['email'] = data['email']
        if 'phone' in data:
            update_data['phone'] = data['phone']
        if 'course' in data:
            update_data['course'] = data['course']
        if 'parent_email' in data:
            update_data['parent_email'] = data['parent_email']
            
        result = mongo.db.students.update_one(
            {'_id': ObjectId(student_id)},
            {'$set': update_data}
        )
        
        if result.matched_count:
            return jsonify({'success': True, 'message': 'Student updated successfully'}), 200
        else:
            return jsonify({'message': 'Student not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/api/students/<student_id>', methods=['DELETE'])
def delete_student(student_id):
    """Deletes a student record."""
    if session.get('user_role') not in ['admin']:
        return jsonify({'message': 'Unauthorized access.'}), 403
        
    try:
        mongo = current_app.mongo
        result = mongo.db.students.delete_one({'_id': ObjectId(student_id)})
        
        if result.deleted_count:
            # Also delete related records
            mongo.db.attendance.delete_many({'student_id': ObjectId(student_id)})
            mongo.db.fees.delete_many({'student_id': ObjectId(student_id)})
            mongo.db.marks.delete_many({'student_id': ObjectId(student_id)})
            
            return jsonify({'success': True, 'message': 'Student deleted successfully'}), 200
        else:
            return jsonify({'message': 'Student not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ==================== AUTHENTICATION ENDPOINTS ====================

@api_bp.route('/api/signup/student', methods=['POST'])
def student_signup_api():
    """API endpoint for student sign up."""
    try:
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
            'password': password,  # Hash in production!
            'course': course,
            'enrollmentDate': datetime.now()
        }
        mongo.db.students.insert_one(new_student)
        
        return jsonify({
            'success': True, 
            'message': 'Account created successfully. You can now log in.', 
            'redirect': url_for('student_bp.student_login_page')
        }), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ==================== FEE MANAGEMENT ENDPOINTS ====================

@api_bp.route('/api/fees', methods=['POST'])
def add_fee_record():
    """Adds a new fee record for a student."""
    try:
        mongo = current_app.mongo
        data = request.json
        student_id = data.get('studentId')
        amount = data.get('amount')
        due_date_str = data.get('dueDate')
        status = data.get('status')
        notes = data.get('notes', '')

        if not all([student_id, amount, due_date_str, status]):
            return jsonify({'message': 'Missing required fee data.'}), 400
        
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
        return jsonify({'message': f'Error: {e}'}), 400

@api_bp.route('/api/fees', methods=['GET'])
def get_fees():
    """Retrieves all fee records, populated with student names."""
    try:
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
        
        return jsonify(fee_records), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/api/fees/<fee_id>', methods=['PUT'])
def update_fee_status(fee_id):
    """Updates fee payment status."""
    try:
        mongo = current_app.mongo
        data = request.json
        status = data.get('status')
        
        if status not in ['Paid', 'Unpaid', 'Pending']:
            return jsonify({'message': 'Invalid status'}), 400
            
        update_data = {'status': status}
        if status == 'Paid':
            update_data['payment_date'] = datetime.now()
            
        result = mongo.db.fees.update_one(
            {'_id': ObjectId(fee_id)},
            {'$set': update_data}
        )
        
        if result.matched_count:
            return jsonify({'success': True, 'message': 'Fee status updated'}), 200
        else:
            return jsonify({'message': 'Fee record not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ==================== ATTENDANCE ENDPOINTS ====================

@api_bp.route('/api/attendance', methods=['POST'])
def mark_attendance():
    """Marks attendance for a student."""
    try:
        mongo = current_app.mongo
        data = request.json
        student_id = data.get('studentId')
        date_str = data.get('date')
        status = data.get('status')
        remarks = data.get('remarks', '')

        if not all([student_id, date_str, status]):
            return jsonify({'message': 'Missing required attendance data.'}), 400

        student_obj_id = ObjectId(student_id)
        date_obj = datetime.strptime(date_str, '%Y-%m-%d')

        mongo.db.attendance.update_one(
            {'student_id': student_obj_id, 'date': date_obj},
            {'$set': {'status': status, 'remarks': remarks, 'updated_at': datetime.now()}},
            upsert=True
        )
        return jsonify({'success': True, 'message': 'Attendance marked.'}), 201
    except Exception as e:
        return jsonify({'message': f'Error marking attendance: {e}'}), 400

@api_bp.route('/api/attendance', methods=['GET'])
def get_attendance():
    """Retrieves attendance records with optional filtering."""
    try:
        mongo = current_app.mongo
        student_id = request.args.get('student_id')
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        query = {}
        if student_id:
            query['student_id'] = ObjectId(student_id)
        if start_date and end_date:
            query['date'] = {
                '$gte': datetime.strptime(start_date, '%Y-%m-%d'),
                '$lte': datetime.strptime(end_date, '%Y-%m-%d')
            }
            
        attendance_records = list(mongo.db.attendance.find(query))
        
        # Get student names
        student_ids = [record['student_id'] for record in attendance_records]
        students = list(mongo.db.students.find({'_id': {'$in': student_ids}}))
        student_map = {str(student['_id']): student['name'] for student in students}
        
        for record in attendance_records:
            record['_id'] = str(record['_id'])
            record['student_name'] = student_map.get(str(record['student_id']), 'Unknown')
            record['student_id'] = str(record['student_id'])
            record['date'] = record['date'].isoformat()
            if 'updated_at' in record:
                record['updated_at'] = record['updated_at'].isoformat()
        
        return jsonify(attendance_records), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ==================== MARKS/GRADES ENDPOINTS ====================

@api_bp.route('/api/marks', methods=['POST'])
def add_test_mark():
    """Adds a test mark for a student."""
    if session.get('user_role') not in ['instructor', 'admin']:
        return jsonify({'message': 'Unauthorized access.'}), 403

    try:
        mongo = current_app.mongo
        data = request.json
        new_mark = {
            'student_id': ObjectId(data.get('studentId')),
            'subject': data.get('subject'),
            'marks': float(data.get('marks')),
            'max_marks': float(data.get('maxMarks', 100)),
            'test_name': data.get('testName', 'Quiz'),
            'date': datetime.now(),
            'instructor_id': session.get('user_data', {}).get('id')
        }
        mongo.db.marks.insert_one(new_mark)
        return jsonify({'success': True, 'message': 'Mark added successfully.'}), 201
    except Exception as e:
        return jsonify({'message': f"Error adding mark: {e}"}), 400

@api_bp.route('/api/marks', methods=['GET'])
def get_marks():
    """Retrieves marks with optional filtering."""
    try:
        mongo = current_app.mongo
        student_id = request.args.get('student_id')
        subject = request.args.get('subject')
        
        query = {}
        if student_id:
            query['student_id'] = ObjectId(student_id)
        if subject:
            query['subject'] = subject
            
        marks = list(mongo.db.marks.find(query))
        
        # Get student names
        student_ids = [mark['student_id'] for mark in marks]
        students = list(mongo.db.students.find({'_id': {'$in': student_ids}}))
        student_map = {str(student['_id']): student['name'] for student in students}
        
        for mark in marks:
            mark['_id'] = str(mark['_id'])
            mark['student_name'] = student_map.get(str(mark['student_id']), 'Unknown')
            mark['student_id'] = str(mark['student_id'])
            mark['date'] = mark['date'].isoformat()
            mark['percentage'] = (mark['marks'] / mark.get('max_marks', 100)) * 100
        
        return jsonify(marks), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ==================== DASHBOARD DATA ENDPOINTS ====================

@api_bp.route('/api/student/data/<student_id>', methods=['GET'])
def get_student_data(student_id):
    """Fetches all data for a single student for their dashboard."""
    try:
        mongo = current_app.mongo
        s_id = ObjectId(student_id)

        fees = list(mongo.db.fees.find({'student_id': s_id}))
        attendance = list(mongo.db.attendance.find({'student_id': s_id}).sort('date', -1).limit(30))
        marks = list(mongo.db.marks.find({'student_id': s_id}).sort('date', -1))

        for item in fees + attendance + marks:
            item['_id'] = str(item['_id'])
            item['student_id'] = str(item['student_id'])
            if 'date' in item:
                item['date'] = item['date'].isoformat()
            if 'due_date' in item:
                item['due_date'] = item['due_date'].isoformat()
            if 'created_at' in item:
                item['created_at'] = item['created_at'].isoformat()

        return jsonify({
            'fees': fees,
            'attendance': attendance,
            'marks': marks
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/api/dashboard/stats', methods=['GET'])
def get_dashboard_stats():
    """Get overall statistics for admin dashboard."""
    if session.get('user_role') not in ['admin']:
        return jsonify({'message': 'Unauthorized access.'}), 403
        
    try:
        mongo = current_app.mongo
        
        total_students = mongo.db.students.count_documents({})
        total_fees = mongo.db.fees.count_documents({})
        paid_fees = mongo.db.fees.count_documents({'status': 'Paid'})
        unpaid_fees = mongo.db.fees.count_documents({'status': 'Unpaid'})
        
        # Recent attendance
        today = datetime.now().date()
        present_today = mongo.db.attendance.count_documents({
            'date': datetime.combine(today, datetime.min.time()),
            'status': 'Present'
        })
        
        stats = {
            'total_students': total_students,
            'total_fees': total_fees,
            'paid_fees': paid_fees,
            'unpaid_fees': unpaid_fees,
            'present_today': present_today,
            'payment_rate': (paid_fees / total_fees * 100) if total_fees > 0 else 0
        }
        
        return jsonify(stats), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ==================== COMMUNICATION ENDPOINTS ====================

@api_bp.route('/api/email/parent', methods=['POST'])
def email_parent():
    """Sends an email to a student's parent."""
    if session.get('user_role') not in ['admin', 'instructor']:
        return jsonify({'message': 'Unauthorized'}), 403

    try:
        mail = current_app.mail
        mongo = current_app.mongo
        data = request.json
        student_id = data.get('studentId')
        subject = data.get('subject', 'Update from TuitionFlow')
        body = data.get('body', 'This is an update regarding your child.')
        
        student = mongo.db.students.find_one({'_id': ObjectId(student_id)})
        if not student:
            return jsonify({'message': 'Student not found.'}), 404
            
        parent_email = student.get('parent_email')
        if not parent_email:
            return jsonify({'message': 'Parent email not found for this student.'}), 404

        msg = Message(
            subject, 
            sender=current_app.config['MAIL_USERNAME'], 
            recipients=[parent_email]
        )
        msg.body = f"Dear Parent,\n\n{body}\n\nRegarding: {student['name']}\nCourse: {student['course']}\n\nBest regards,\nTuitionFlow Team"
        mail.send(msg)
        
        return jsonify({'success': True, 'message': 'Email sent successfully.'}), 200
    except Exception as e:
        return jsonify({'message': f'Failed to send email: {e}'}), 500

# ==================== SEARCH AND FILTER ENDPOINTS ====================

@api_bp.route('/api/search/students', methods=['GET'])
def search_students():
    """Search students by name, email, or course."""
    try:
        mongo = current_app.mongo
        search_term = request.args.get('q', '')
        course_filter = request.args.get('course')
        
        query = {}
        if search_term:
            query['$or'] = [
                {'name': {'$regex': search_term, '$options': 'i'}},
                {'email': {'$regex': search_term, '$options': 'i'}}
            ]
        if course_filter:
            query['course'] = course_filter
            
        students = list(mongo.db.students.find(query))
        for student in students:
            student['_id'] = str(student['_id'])
            if 'enrollmentDate' in student and isinstance(student['enrollmentDate'], datetime):
                student['enrollmentDate'] = student['enrollmentDate'].isoformat()
        
        return jsonify(students), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ==================== ANALYTICS ENDPOINTS ====================

@api_bp.route('/api/analytics/attendance', methods=['GET'])
def attendance_analytics():
    """Get attendance analytics."""
    if session.get('user_role') not in ['admin', 'instructor']:
        return jsonify({'message': 'Unauthorized access.'}), 403
        
    try:
        mongo = current_app.mongo
        
        # Get attendance data for the last 30 days
        thirty_days_ago = datetime.now() - timedelta(days=30)
        
        pipeline = [
            {'$match': {'date': {'$gte': thirty_days_ago}}},
            {'$group': {
                '_id': '$status',
                'count': {'$sum': 1}
            }}
        ]
        
        attendance_stats = list(mongo.db.attendance.aggregate(pipeline))
        
        return jsonify(attendance_stats), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/api/analytics/fees', methods=['GET'])
def fee_analytics():
    """Get fee collection analytics."""
    if session.get('user_role') not in ['admin']:
        return jsonify({'message': 'Unauthorized access.'}), 403
        
    try:
        mongo = current_app.mongo
        
        pipeline = [
            {'$group': {
                '_id': '$status',
                'total_amount': {'$sum': '$amount'},
                'count': {'$sum': 1}
            }}
        ]
        
        fee_stats = list(mongo.db.fees.aggregate(pipeline))
        
        return jsonify(fee_stats), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500