from flask import Blueprint, request, jsonify
from db.database import get_all, get_one, run_stmt
from middleware.auth import require_auth

faculty_bp = Blueprint('faculty', __name__, url_prefix='/api/faculty')

@faculty_bp.route('/', methods=['GET'])
@require_auth
def list_faculty():
    faculty = get_all('SELECT * FROM faculty ORDER BY name ASC')
    
    # Get assignments to show duties
    assignments = get_all('''
        SELECT da.faculty_id, s.date, s.shift, r.room_number 
        FROM duty_assignments da 
        JOIN sessions s ON da.session_id = s.id 
        JOIN rooms r ON da.room_id = r.id
        ORDER BY s.date ASC, s.id ASC
    ''')
    
    duties_by_faculty = {}
    for a in assignments:
        fid = a['faculty_id']
        if fid not in duties_by_faculty:
            duties_by_faculty[fid] = []
        duties_by_faculty[fid].append({
            'date': a['date'], 
            'shift': a['shift'],
            'room_number': a['room_number']
        })

    for f in faculty:
        f['duties'] = duties_by_faculty.get(f['id'], [])

    return jsonify(faculty)

@faculty_bp.route('/', methods=['POST'])
@require_auth
def add_faculty():
    data = request.get_json()
    name = data.get('name')
    role = data.get('role')
    email = data.get('email')
    
    if not name or not role or not email:
        return jsonify({'error': 'Name, role, and email are required'}), 400
    if role not in ['Teacher', 'TA']:
        return jsonify({'error': 'Role must be Teacher or TA'}), 400

    existing = get_one('SELECT id FROM faculty WHERE email = ?', (email,))
    if existing:
        return jsonify({'error': 'A faculty member with this email already exists'}), 409

    result = run_stmt('INSERT INTO faculty (name, role, email) VALUES (?, ?, ?)', (name, role, email))
    faculty = get_one('SELECT * FROM faculty WHERE id = ?', (result['lastInsertRowid'],))
    return jsonify(faculty), 201

@faculty_bp.route('/<int:fid>', methods=['PUT'])
@require_auth
def update_faculty(fid):
    data = request.get_json()
    name = data.get('name')
    role = data.get('role')
    email = data.get('email')

    existing = get_one('SELECT * FROM faculty WHERE id = ?', (fid,))
    if not existing:
        return jsonify({'error': 'Faculty not found'}), 404

    if email and email != existing['email']:
        email_taken = get_one('SELECT id FROM faculty WHERE email = ? AND id != ?', (email, fid))
        if email_taken:
            return jsonify({'error': 'Email already in use by another faculty member'}), 409

    run_stmt('UPDATE faculty SET name = ?, role = ?, email = ? WHERE id = ?',
             (name or existing['name'], role or existing['role'], email or existing['email'], fid))

    updated = get_one('SELECT * FROM faculty WHERE id = ?', (fid,))
    return jsonify(updated)

@faculty_bp.route('/<int:fid>', methods=['DELETE'])
@require_auth
def delete_faculty(fid):
    existing = get_one('SELECT * FROM faculty WHERE id = ?', (fid,))
    if not existing:
        return jsonify({'error': 'Faculty not found'}), 404

    run_stmt('DELETE FROM faculty WHERE id = ?', (fid,))
    return jsonify({'success': True, 'message': f'Faculty "{existing["name"]}" deleted'})
