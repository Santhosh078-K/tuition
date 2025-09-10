# tuition-flask-project/__init__.py
# This file contains the application factory and global configurations.

import os
from flask import Flask, session, redirect, url_for
from flask_pymongo import PyMongo
from flask_cors import CORS
from flask_mail import Mail
from bson import ObjectId

def create_app():
    """Application factory function to create a Flask app instance."""
    app = Flask(__name__, instance_relative_config=True)
    
    # Configure the app
    app.config["MONGO_URI"] = "mongodb://localhost:27017/tuition_db"
    app.secret_key = 'super-secret-key-for-session' 

    # Email Configuration
    app.config['MAIL_SERVER'] = 'smtp.gmail.com'
    app.config['MAIL_PORT'] = 587
    app.config['MAIL_USE_TLS'] = True
    # IMPORTANT: Replace with your actual email credentials for this to work
    app.config['MAIL_USERNAME'] = os.environ.get('MAIL_USERNAME', 'your-email@example.com') 
    app.config['MAIL_PASSWORD'] = os.environ.get('MAIL_PASSWORD', 'your-email-password')
    
    # Enable CORS
    CORS(app)

    # Initialize Extensions
    mongo = PyMongo(app)
    mail = Mail(app)

    # Store global objects for blueprints to access
    app.mongo = mongo
    app.mail = mail
    
    # Register blueprints
    from .blueprints.student import student_bp
    from .blueprints.admin import admin_bp
    from .blueprints.instructor import instructor_bp
    from .blueprints.api import api_bp
    
    app.register_blueprint(student_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(instructor_bp)
    app.register_blueprint(api_bp)

    @app.route('/logout')
    def logout():
        """Clears the session and redirects to the public homepage."""
        session.clear()
        return redirect(url_for('student_bp.student_public_home'))

    return app
