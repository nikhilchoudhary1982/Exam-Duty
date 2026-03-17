from flask import Blueprint, request, jsonify
from db.database import get_all, get_one, run_stmt
from middleware.auth import require_auth

rooms_bp = Blueprint('rooms', __name__, url_prefix='/api/rooms')

@rooms_bp.route('/', methods=['GET'])
@require_auth
def list_rooms():
    rooms = get_all('SELECT * FROM rooms ORDER BY room_number ASC')
    return jsonify(rooms)

@rooms_bp.route('/', methods=['POST'])
@require_auth
def add_room():
    data = request.get_json()
    room_number = data.get('room_number')
    capacity = data.get('capacity')
    
    if not room_number or capacity is None:
        return jsonify({'error': 'Room number and capacity are required'}), 400
    
    try:
        capacity = int(capacity)
    except ValueError:
        return jsonify({'error': 'Capacity must be a number'}), 400

    if capacity <= 0:
        return jsonify({'error': 'Capacity must be a positive number'}), 400

    existing = get_one('SELECT id FROM rooms WHERE room_number = ?', (room_number,))
    if existing:
        return jsonify({'error': 'A room with this number already exists'}), 409

    result = run_stmt('INSERT INTO rooms (room_number, capacity) VALUES (?, ?)', (room_number, capacity))
    room = get_one('SELECT * FROM rooms WHERE id = ?', (result['lastInsertRowid'],))
    return jsonify(room), 201

@rooms_bp.route('/<int:rid>', methods=['PUT'])
@require_auth
def update_room(rid):
    data = request.get_json()
    room_number = data.get('room_number')
    capacity = data.get('capacity')

    existing = get_one('SELECT * FROM rooms WHERE id = ?', (rid,))
    if not existing:
        return jsonify({'error': 'Room not found'}), 404

    if room_number and room_number != existing['room_number']:
        taken = get_one('SELECT id FROM rooms WHERE room_number = ? AND id != ?', (room_number, rid))
        if taken:
            return jsonify({'error': 'Room number already in use'}), 409

    new_capacity = int(capacity) if capacity is not None else existing['capacity']
    run_stmt('UPDATE rooms SET room_number = ?, capacity = ? WHERE id = ?',
             (room_number or existing['room_number'], new_capacity, rid))

    updated = get_one('SELECT * FROM rooms WHERE id = ?', (rid,))
    return jsonify(updated)

@rooms_bp.route('/<int:rid>', methods=['DELETE'])
@require_auth
def delete_room(rid):
    existing = get_one('SELECT * FROM rooms WHERE id = ?', (rid,))
    if not existing:
        return jsonify({'error': 'Room not found'}), 404

    run_stmt('DELETE FROM rooms WHERE id = ?', (rid,))
    return jsonify({'success': True, 'message': f'Room "{existing["room_number"]}" deleted'})
