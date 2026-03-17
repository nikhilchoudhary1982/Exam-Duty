from flask import Blueprint, request, jsonify
from db.database import get_all, get_one, run_stmt
from middleware.auth import require_auth

assignments_bp = Blueprint('assignments', __name__, url_prefix='/api/assignments')

@assignments_bp.route('/', methods=['GET'])
@require_auth
def list_assignments():
    session_id = request.args.get('session_id')
    date = request.args.get('date')
    
    query = '''
        SELECT da.*, 
               f.name AS faculty_name, f.role AS faculty_role, f.email AS faculty_email,
               r.room_number, r.capacity,
               s.date, s.shift
        FROM duty_assignments da
        JOIN faculty f ON da.faculty_id = f.id
        JOIN rooms r ON da.room_id = r.id
        JOIN sessions s ON da.session_id = s.id
    '''
    conditions = []
    params = []

    if session_id:
        conditions.append('da.session_id = ?')
        params.append(int(session_id))
    if date:
        conditions.append('s.date = ?')
        params.append(date)
    
    if conditions:
        query += ' WHERE ' + ' AND '.join(conditions)
    query += ' ORDER BY s.date ASC, s.shift ASC, r.room_number ASC'

    assignments = get_all(query, tuple(params))
    return jsonify(assignments)

@assignments_bp.route('/available', methods=['GET'])
@require_auth
def list_available_faculty():
    session_id = request.args.get('session_id')
    if not session_id:
        return jsonify({'error': 'session_id is required'}), 400

    sid = int(session_id)
    available = get_all('''
        SELECT f.* FROM faculty f
        WHERE f.id NOT IN (
          SELECT a.faculty_id FROM availability a WHERE a.session_id = ?
        )
        AND f.id NOT IN (
          SELECT da.faculty_id FROM duty_assignments da WHERE da.session_id = ?
        )
        ORDER BY f.role ASC, f.name ASC
    ''', (sid, sid))

    return jsonify(available)

@assignments_bp.route('/matrix', methods=['GET'])
@require_auth
def list_matrix():
    session_id = request.args.get('session_id')
    if not session_id:
        return jsonify({'error': 'session_id is required'}), 400

    sid = int(session_id)
    rooms = get_all('SELECT * FROM rooms ORDER BY room_number ASC')
    assignments = get_all('''
        SELECT da.*, f.name AS faculty_name, f.role AS faculty_role, f.email AS faculty_email,
               r.room_number, r.capacity
        FROM duty_assignments da
        JOIN faculty f ON da.faculty_id = f.id
        JOIN rooms r ON da.room_id = r.id
        WHERE da.session_id = ?
    ''', (sid,))

    matrix = []
    for room in rooms:
        assignment = next((a for a in assignments if a['room_id'] == room['id']), None)
        matrix.append({
            'room': room,
            'assignment': assignment
        })

    return jsonify(matrix)

@assignments_bp.route('/', methods=['POST'])
@require_auth
def add_assignment():
    data = request.get_json()
    faculty_id = data.get('faculty_id')
    room_id = data.get('room_id')
    session_id = data.get('session_id')

    if not faculty_id or not room_id or not session_id:
        return jsonify({'error': 'Faculty ID, Room ID, and Session ID are required'}), 400

    fid = int(faculty_id)
    rid = int(room_id)
    sid = int(session_id)

    # Basic validations
    faculty = get_one('SELECT * FROM faculty WHERE id = ?', (fid,))
    if not faculty: return jsonify({'error': 'Faculty not found'}), 404
    
    room = get_one('SELECT * FROM rooms WHERE id = ?', (rid,))
    if not room: return jsonify({'error': 'Room not found'}), 404
    
    sess = get_one('SELECT * FROM sessions WHERE id = ?', (sid,))
    if not sess: return jsonify({'error': 'Session not found'}), 404

    # Conflict checks
    if get_one('SELECT id FROM availability WHERE faculty_id = ? AND session_id = ?', (fid, sid)):
        return jsonify({'error': f"{faculty['name']} is unavailable"}), 409
    
    if get_one('SELECT id FROM duty_assignments WHERE faculty_id = ? AND session_id = ?', (fid, sid)):
        return jsonify({'error': f"{faculty['name']} already assigned"}), 409
        
    if get_one('SELECT id FROM duty_assignments WHERE room_id = ? AND session_id = ?', (rid, sid)):
        return jsonify({'error': f"Room {room['room_number']} already assigned"}), 409

    result = run_stmt('INSERT INTO duty_assignments (faculty_id, room_id, session_id) VALUES (?, ?, ?)', (fid, rid, sid))
    assignment = get_one('''
        SELECT da.*, f.name AS faculty_name, f.role AS faculty_role,
               r.room_number, r.capacity, s.date, s.shift
        FROM duty_assignments da
        JOIN faculty f ON da.faculty_id = f.id
        JOIN rooms r ON da.room_id = r.id
        JOIN sessions s ON da.session_id = s.id
        WHERE da.id = ?
    ''', (result['lastInsertRowid'],))

    return jsonify(assignment), 201

@assignments_bp.route('/<int:aid>', methods=['DELETE'])
@require_auth
def delete_assignment(aid):
    run_stmt('DELETE FROM duty_assignments WHERE id = ?', (aid,))
    return jsonify({'success': True, 'message': 'Assignment removed'})
