from flask import Blueprint, request, jsonify
from db.database import get_all, get_one, run_stmt
from middleware.auth import require_auth

availability_bp = Blueprint('availability', __name__, url_prefix='/api/availability')

@availability_bp.route('/', methods=['GET'])
@require_auth
def list_availability():
    session_id = request.args.get('session_id')
    faculty_id = request.args.get('faculty_id')
    
    query = '''
        SELECT a.*, f.name AS faculty_name, f.role AS faculty_role,
               s.date, s.shift
        FROM availability a
        JOIN faculty f ON a.faculty_id = f.id
        JOIN sessions s ON a.session_id = s.id
    '''
    conditions = []
    params = []

    if session_id:
        conditions.append('a.session_id = ?')
        params.append(int(session_id))
    if faculty_id:
        conditions.append('a.faculty_id = ?')
        params.append(int(faculty_id))
    
    if conditions:
        query += ' WHERE ' + ' AND '.join(conditions)
    query += ' ORDER BY s.date ASC, f.name ASC'

    records = get_all(query, tuple(params))
    return jsonify(records)

@availability_bp.route('/', methods=['POST'])
@require_auth
def add_availability():
    data = request.get_json()
    faculty_id = data.get('faculty_id')
    session_id = data.get('session_id')

    if not faculty_id or not session_id:
        return jsonify({'error': 'Faculty ID and Session ID are required'}), 400

    fid = int(faculty_id)
    sid = int(session_id)

    # Check existence
    faculty = get_one('SELECT id FROM faculty WHERE id = ?', (fid,))
    if not faculty:
        return jsonify({'error': 'Faculty not found'}), 404

    session_rec = get_one('SELECT id FROM sessions WHERE id = ?', (sid,))
    if not session_rec:
        return jsonify({'error': 'Session not found'}), 404

    # Check for conflicts
    existing = get_one('SELECT id FROM availability WHERE faculty_id = ? AND session_id = ?', (fid, sid))
    if existing:
        return jsonify({'error': 'Faculty is already marked unavailable for this session'}), 409

    assignment = get_one('SELECT id FROM duty_assignments WHERE faculty_id = ? AND session_id = ?', (fid, sid))
    if assignment:
        return jsonify({'error': 'Faculty already has a duty assignment for this session.'}), 409

    result = run_stmt('INSERT INTO availability (faculty_id, session_id) VALUES (?, ?)', (fid, sid))
    record = get_one('''
        SELECT a.*, f.name AS faculty_name, f.role AS faculty_role, s.date, s.shift
        FROM availability a
        JOIN faculty f ON a.faculty_id = f.id
        JOIN sessions s ON a.session_id = s.id
        WHERE a.id = ?
    ''', (result['lastInsertRowid'],))
    
    return jsonify(record), 201

@availability_bp.route('/<int:aid>', methods=['DELETE'])
@require_auth
def delete_availability(aid):
    existing = get_one('SELECT * FROM availability WHERE id = ?', (aid,))
    if not existing:
        return jsonify({'error': 'Availability record not found'}), 404

    run_stmt('DELETE FROM availability WHERE id = ?', (aid,))
    return jsonify({'success': True, 'message': 'Unavailability removed'})
