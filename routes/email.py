import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from flask import Blueprint, request, jsonify
from db.database import get_all, get_one
from middleware.auth import require_auth

email_bp = Blueprint('email', __name__, url_prefix='/api/email')

def get_smtp_config():
    return {
        'host': str(os.getenv('SMTP_HOST', 'smtp.gmail.com')),
        'port': int(os.getenv('SMTP_PORT', '587')),
        'user': str(os.getenv('SMTP_USER', '')),
        'pass': str(os.getenv('SMTP_PASS', '')),
        'from': str(os.getenv('SMTP_FROM') or os.getenv('SMTP_USER') or '')
    }

def send_mail(to_email, subject, html_content):
    config = get_smtp_config()
    smtp_user = config['user']
    smtp_pass = config['pass']
    smtp_host = str(config['host'])
    smtp_port = int(config['port'])
    smtp_from = str(config['from'])

    if not smtp_user or not smtp_pass:
        raise Exception("SMTP credentials not configured")

    msg = MIMEMultipart()
    msg['From'] = smtp_from
    msg['To'] = str(to_email)
    msg['Subject'] = str(subject)
    msg.attach(MIMEText(html_content, 'html'))

    with smtplib.SMTP(smtp_host, smtp_port) as server:
        server.starttls()
        server.login(str(smtp_user), str(smtp_pass))
        server.send_message(msg)

def send_reset_email(admin_email, token):
    reset_link = f"http://localhost:3000/reset-password?token={token}"
    html = f'''
        <div style="font-family: sans-serif; padding: 20px;">
          <h2>Password Reset Request</h2>
          <p>Click below to reset your password:</p>
          <a href="{reset_link}" style="background: #667eea; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">Reset Password</a>
          <p>Link expires in 1 hour.</p>
        </div>
    '''
    send_mail(admin_email, "Password Reset Request", html)

@email_bp.route('/send-faculty', methods=['POST'])
@require_auth
def send_faculty():
    data = request.get_json()
    faculty_id = data.get('faculty_id')
    
    faculty = get_one('SELECT * FROM faculty WHERE id = ?', (int(faculty_id),))
    if not faculty: return jsonify({'error': 'Not found'}), 404

    duties = get_all('''
        SELECT da.*, r.room_number, s.date, s.shift
        FROM duty_assignments da
        JOIN rooms r ON da.room_id = r.id
        JOIN sessions s ON da.session_id = s.id
        WHERE da.faculty_id = ?
    ''', (faculty['id'],))

    # Simplified HTML for now
    html = f"<h2>Schedule for {faculty['name']}</h2><ul>"
    for d in duties:
        html += f"<li>{d['date']} {d['shift']} - Room {d['room_number']}</li>"
    html += "</ul>"
    
    try:
        send_mail(faculty['email'], "Your Schedule", html)
        return jsonify({'success': True, 'message': 'Schedule email sent to faculty'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@email_bp.route('/send-one', methods=['POST'])
@require_auth
def send_one():
    data = request.get_json()
    assignment_id = data.get('assignment_id')
    
    assignment = get_one('''
        SELECT da.*, f.name AS faculty_name, f.email AS faculty_email,
               r.room_number, s.date, s.shift
        FROM duty_assignments da
        JOIN faculty f ON da.faculty_id = f.id
        JOIN rooms r ON da.room_id = r.id
        JOIN sessions s ON da.session_id = s.id
        WHERE da.id = ?
    ''', (int(assignment_id),))
    
    if not assignment: return jsonify({'error': 'Assignment not found'}), 404

    html = f'''
        <div style="font-family: sans-serif; padding: 20px;">
          <h2>Invigilation Assignment</h2>
          <p>Hello {assignment['faculty_name']},</p>
          <p>You have been assigned a new duty:</p>
          <table style="border-collapse: collapse; width: 100%;">
            <tr><td style="padding: 8px; border-bottom: 1px solid #ddd;"><b>Date:</b></td><td style="padding: 8px; border-bottom: 1px solid #ddd;">{assignment['date']}</td></tr>
            <tr><td style="padding: 8px; border-bottom: 1px solid #ddd;"><b>Shift:</b></td><td style="padding: 8px; border-bottom: 1px solid #ddd;">{assignment['shift']}</td></tr>
            <tr><td style="padding: 8px; border-bottom: 1px solid #ddd;"><b>Room:</b></td><td style="padding: 8px; border-bottom: 1px solid #ddd;">{assignment['room_number']}</td></tr>
          </table>
          <p>Please be on time. Thank you!</p>
        </div>
    '''
    
    try:
        send_mail(assignment['faculty_email'], "New Duty Assignment", html)
        return jsonify({'success': True, 'message': 'Schedule email sent to faculty'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500
