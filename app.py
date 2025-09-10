# app.py - Fixed Main Flask Application
from flask import Flask, session, redirect, url_for
from flask_pymongo import PyMongo
from flask_cors import CORS
from flask_mail import Mail
import os

def create_app():
    """Application factory function to create a Flask app instance."""
    app = Flask(__name__, instance_relative_config=True)
    
    # Configure the app
    app.config["MONGO_URI"] = "mongodb://localhost:27017/tuition_db"
    app.secret_key = 'super-secret-key-for-session-change-in-production'
    
    # Email Configuration
    app.config['MAIL_SERVER'] = 'smtp.gmail.com'
    app.config['MAIL_PORT'] = 587
    app.config['MAIL_USE_TLS'] = True
    app.config['MAIL_USERNAME'] = os.environ.get('MAIL_USERNAME', 'your-email@gmail.com')
    app.config['MAIL_PASSWORD'] = os.environ.get('MAIL_PASSWORD', 'your-app-password')
    
    # Initialize Extensions
    mongo = PyMongo(app)
    mail = Mail(app)
    CORS(app)
    
    # Store extensions on app for blueprints to access
    app.mongo = mongo
    app.mail = mail
    
    # Register blueprints
    from blueprints.student import student_bp
    from blueprints.admin import admin_bp
    from blueprints.instructor import instructor_bp
    from blueprints.api import api_bp
    
    app.register_blueprint(student_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(instructor_bp)
    app.register_blueprint(api_bp)
    
    @app.route('/logout')
    def logout():
        """Clears the session and redirects to the public homepage."""
        session.clear()
        return redirect(url_for('student_bp.student_public_home'))
    
    # Initialize database with sample data
    with app.app_context():
        init_database(mongo)
    
    return app

def init_database(mongo):
    """Initialize database with sample data if empty."""
    try:
        # Check if we already have data
        if mongo.db.students.count_documents({}) > 0:
            return
        
        # Sample students
        sample_students = [
            {
                'name': 'Alice Smith',
                'email': 'alice.smith@example.com',
                'password': 'studentpass',
                'phone': '123-456-7890',
                'course': 'Mathematics',
                'parent_email': 'parent.alice@example.com',
                'enrollmentDate': '2024-01-15'
            },
            {
                'name': 'Bob Johnson',
                'email': 'bob.johnson@example.com',
                'password': 'studentpass',
                'phone': '123-456-7891',
                'course': 'Physics',
                'parent_email': 'parent.bob@example.com',
                'enrollmentDate': '2024-02-01'
            },
            {
                'name': 'Carol Davis',
                'email': 'carol.davis@example.com',
                'password': 'studentpass',
                'phone': '123-456-7892',
                'course': 'Chemistry',
                'parent_email': 'parent.carol@example.com',
                'enrollmentDate': '2024-01-20'
            }
        ]
        
        # Sample instructors
        sample_instructors = [
            {
                'name': 'Dr. John Teacher',
                'email': 'instructor@example.com',
                'password': 'instructorpass',
                'subject': 'Mathematics',
                'phone': '555-123-4567'
            },
            {
                'name': 'Prof. Sarah Wilson',
                'email': 'sarah.wilson@example.com',
                'password': 'instructorpass',
                'subject': 'Physics',
                'phone': '555-123-4568'
            }
        ]
        
        # Insert sample data
        mongo.db.students.insert_many(sample_students)
        mongo.db.instructors.insert_many(sample_instructors)
        
        print("Sample data inserted successfully!")
        
    except Exception as e:
        print(f"Error initializing database: {e}")

# Create the app instance
app = create_app()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)