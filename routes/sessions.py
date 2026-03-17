from flask import Blueprint, request, jsonify
from db.database import get_all, get_one, run_stmt
from middleware.auth import require_auth

sessions_bp = Blueprint('sessions', __name__, url_prefix='/api/sessions')

SHIFT_ORDER = "CASE shift WHEN 'Morning' THEN 1 WHEN 'Afternoon' THEN 2 WHEN 'Evening' THEN 3 END"

@sessions_bp.route('/', methods=['GET'])
@require_auth
def list_sessions():
    date = request.args.get('date')
    if date:
        sessions = get_all(f'SELECT * FROM sessions WHERE date = ? ORDER BY date ASC, {SHIFT_ORDER}', (date,))
    else:
        sessions = get_all(f'SELECT * FROM sessions ORDER BY date ASC, {SHIFT_ORDER}')
    return jsonify(sessions)

@sessions_bp.route('/dates', methods=['GET'])
@require_auth
def list_dates():
    dates = get_all('SELECT DISTINCT date FROM sessions ORDER BY date ASC')
    return jsonify([d['date'] for d in dates])

@sessions_bp.route('/', methods=['POST'])
@require_auth
def add_sessions():
    data = request.get_json()
    date = data.get('date')
    specific_shifts = data.get('shifts')
    shifts_count = data.get('shiftsCount')
    
    if not date:
        return jsonify({'error': 'Date is required'}), 400

    existing = get_all('SELECT id, shift FROM sessions WHERE date = ?', (date,))
    
    shifts = []
    if specific_shifts and isinstance(specific_shifts, list):
        existing_names = [e['shift'] for e in existing]
        shifts = [s for s in specific_shifts if s not in existing_names]
        
        if not shifts:
            return jsonify({'error': 'All these shifts already exist for this date'}), 409
    else:
        if existing:
            return jsonify({'error': 'Sessions already exist for this date'}), 409
        
        count = int(shifts_count) if shifts_count else 3
        if count == 1: shifts = ['Morning']
        elif count == 2: shifts = ['Morning', 'Afternoon']
        elif count == 3: shifts = ['Morning', 'Afternoon', 'Evening']
        else:
            shifts = [f'Shift {i}' for i in range(1, count + 1)]

    for shift in shifts:
        run_stmt('INSERT INTO sessions (date, shift) VALUES (?, ?)', (date, shift))

    sessions = get_all('SELECT * FROM sessions WHERE date = ? ORDER BY id ASC', (date,))
    return jsonify(sessions), 201

@sessions_bp.route('/<int:sid>', methods=['DELETE'])
@require_auth
def delete_session(sid):
    existing = get_one('SELECT * FROM sessions WHERE id = ?', (sid,))
    if not existing:
        return jsonify({'error': 'Session not found'}), 404

    run_stmt('DELETE FROM sessions WHERE id = ?', (sid,))
    return jsonify({'success': True, 'message': f"Session deleted ({existing['date']} - {existing['shift']})"})

@sessions_bp.route('/date/<string:date>', methods=['DELETE'])
@require_auth
def delete_sessions_by_date(date):
    result = run_stmt('DELETE FROM sessions WHERE date = ?', (date,))
    return jsonify({'success': True, 'message': f"{result['changes']} sessions deleted for {date}"})
