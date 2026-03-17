import os
from dotenv import load_dotenv

# Load environment variables at the very beginning
load_dotenv()

from flask import Flask, render_template, session, redirect, url_for
from flask_session import Session
from db.database import init_database

from routes.auth import auth_bp
from routes.faculty import faculty_bp
from routes.rooms import rooms_bp
from routes.sessions import sessions_bp
from routes.availability import availability_bp
from routes.assignments import assignments_bp
from routes.email import email_bp

app = Flask(__name__, 
            static_folder='public', 
            static_url_path='/public',
            template_folder='views')
app.url_map.strict_slashes = False

# Initialize database
init_database()

# App configuration
app.config['SECRET_KEY'] = os.getenv('SESSION_SECRET', 'fallback-secret-key')
app.config['SESSION_TYPE'] = 'filesystem'
Session(app)

# Register blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(faculty_bp)
app.register_blueprint(rooms_bp)
app.register_blueprint(sessions_bp)
app.register_blueprint(availability_bp)
app.register_blueprint(assignments_bp)
app.register_blueprint(email_bp)

@app.route('/favicon.ico')
def favicon():
    return '', 204

@app.route('/')
def dashboard():
    if 'adminId' not in session:
        return redirect(url_for('auth.login'))
    return render_template('dashboard.html', admin=session.get('adminUser'))

@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    return render_template('500.html'), 500

if __name__ == '__main__':
    port = int(os.getenv('PORT', 3000))
    app.run(host='0.0.0.0', port=port, debug=True)
