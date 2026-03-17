from flask import Blueprint, render_template, request, session, redirect, url_for, jsonify
import bcrypt
import secrets
from datetime import datetime, timedelta
from db.database import get_one, run_stmt

# We will import send_reset_email from email blueprint later
from routes.email import send_reset_email

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        return api_login()
    if 'adminId' in session:
        return redirect(url_for('dashboard'))
    return render_template('login.html')

@auth_bp.route('/api/auth/login', methods=['POST'])
def api_login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        return jsonify({'error': 'Username and password are required'}), 400

    admin = get_one('SELECT * FROM admin WHERE username = ?', (username,))
    
    if admin and bcrypt.checkpw(password.encode('utf_8'), admin['password_hash'].encode('utf_8')):
        session['adminId'] = admin['id']
        session['adminUser'] = admin['username']
        # Clear any reset tokens on success
        run_stmt('UPDATE admin SET reset_token = NULL, reset_expiry = NULL WHERE id = ?', (admin['id'],))
        return jsonify({'success': True, 'message': 'Login successful'})
    
    return jsonify({'error': 'Invalid username or password'}), 401

@auth_bp.route('/logout', methods=['GET', 'POST'])
def logout():
    session.clear()
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or \
       'application/json' in request.headers.get('Accept', ''):
        return jsonify({'success': True, 'message': 'Logged out successfully'})
    return redirect(url_for('auth.login'))

@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        return api_forgot_password()
    return render_template('forgot-password.html')

@auth_bp.route('/api/auth/forgot-password', methods=['POST'])
def api_forgot_password():
    data = request.get_json()
    email = data.get('email')

    if not email:
        return jsonify({'error': 'Email is required'}), 400

    admin = get_one('SELECT * FROM admin WHERE email = ?', (email,))
    if not admin:
        # Don't reveal if account exists
        return jsonify({'success': True, 'message': 'If an account exists with this email, a reset link has been sent.'})

    token = secrets.token_urlsafe(32)
    expiry = datetime.now() + timedelta(hours=1)

    run_stmt('UPDATE admin SET reset_token = ?, reset_expiry = ? WHERE id = ?', (token, expiry, admin['id']))
    
    # Placeholder for email sending
    send_reset_email(admin['email'], token)
    
    return jsonify({'success': True, 'message': 'If an account exists with this email, a reset link has been sent.'})

@auth_bp.route('/reset-password', methods=['GET', 'POST'])
def reset_password_page():
    if request.method == 'POST':
        return api_reset_password()
        
    token = request.args.get('token')
    if not token:
        return redirect(url_for('auth.login'))
    
    admin = get_one('SELECT * FROM admin WHERE reset_token = ? AND reset_expiry > ?', (token, datetime.now()))
    if not admin:
        return "Invalid or expired token", 400
        
    return render_template('reset-password.html', token=token)

@auth_bp.route('/api/auth/reset-password', methods=['POST'])
def api_reset_password():
    data = request.get_json()
    token = data.get('token')
    new_password = data.get('password')

    if not token or not new_password:
        return jsonify({'error': 'Token and new password are required'}), 400

    admin = get_one('SELECT * FROM admin WHERE reset_token = ? AND reset_expiry > ?', (token, datetime.now()))
    if not admin:
        return jsonify({'error': 'Invalid or expired token'}), 400

    password_hash = bcrypt.hashpw(new_password.encode('utf_8'), bcrypt.gensalt()).decode('utf_8')
    run_stmt('UPDATE admin SET password_hash = ?, reset_token = NULL, reset_expiry = NULL WHERE id = ?', (password_hash, admin['id']))
    
    return jsonify({'success': True, 'message': 'Password has been reset successfully.'})
