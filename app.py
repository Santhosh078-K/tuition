# tuition-flask-project/app.py
# This is the main Python Flask application.
# It handles all routing, including serving HTML pages and API endpoints.

from flask import Flask, request, jsonify, render_template, redirect, url_for, session
from flask_pymongo import PyMongo
from flask_cors import CORS
from flask_mail import Mail
from bson import ObjectId
from datetime import datetime

# --- MongoDB Configuration ---
# IMPORTANT: Replace the connection string below with your actual MongoDB URI.
MONGO_URI = "mongodb://localhost:27017/tuition_db"

# Initialize extensions without an app object.
# They will be connected to the app in the factory.
mongo = PyMongo()
mail = Mail()

def create_app():
    """Application factory function to create a Flask app instance."""
    app = Flask(__name__, instance_relative_config=True)
    
    # --- Configuration ---
    app.config["MONGO_URI"] = MONGO_URI
    app.secret_key = 'super-secret-key-for-session' 
    app.config['MAIL_SERVER'] = 'smtp.gmail.com'
    app.config['MAIL_PORT'] = 587
    app.config['MAIL_USE_TLS'] = True
    # IMPORTANT: Replace with your actual email credentials for this to work
    app.config['MAIL_USERNAME'] = 'your-email@example.com' 
    app.config['MAIL_PASSWORD'] = 'your-email-password'
    
    # --- Initialize Extensions with App ---
    mongo.init_app(app)
    mail.init_app(app)
    CORS(app)

    # --- Register Blueprints ---
    from blueprints.student import student_bp
    from blueprints.admin import admin_bp
    from blueprints.instructor import instructor_bp
    from blueprints.api import api_bp
    
    app.register_blueprint(student_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(instructor_bp)
    app.register_blueprint(api_bp)

    # --- Shared Routes ---
    @app.route('/logout')
    def logout():
        """Clears the session and redirects to the public homepage."""
        session.clear()
        return redirect(url_for('student_bp.student_public_home'))

    return app

# --- App Execution ---
app = create_app()

if __name__ == '__main__':
    # Use 0.0.0.0 to make the server accessible from any machine on the network
    # Set debug=True for automatic reloads on code changes
    app.run(host='0.0.0.0', port=5000, debug=True)

