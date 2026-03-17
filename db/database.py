import sqlite3
import os
import bcrypt
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), 'invigilation.db')

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_database():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create tables
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS admin (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            email TEXT,
            reset_token TEXT,
            reset_expiry DATETIME
        )''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS faculty (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('Teacher', 'TA')),
            email TEXT NOT NULL UNIQUE,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS rooms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_number TEXT NOT NULL UNIQUE,
            capacity INTEGER NOT NULL CHECK(capacity > 0),
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            shift TEXT NOT NULL CHECK(shift IN ('Morning', 'Afternoon', 'Evening')),
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(date, shift)
        )''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS availability (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            faculty_id INTEGER NOT NULL,
            session_id INTEGER NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(faculty_id, session_id),
            FOREIGN KEY (faculty_id) REFERENCES faculty(id) ON DELETE CASCADE,
            FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
        )''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS duty_assignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            faculty_id INTEGER NOT NULL,
            room_id INTEGER NOT NULL,
            session_id INTEGER NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(faculty_id, session_id),
            UNIQUE(room_id, session_id),
            FOREIGN KEY (faculty_id) REFERENCES faculty(id) ON DELETE CASCADE,
            FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE,
            FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
        )''')

    # Default admin
    cursor.execute('SELECT id FROM admin WHERE username = ?', ('admin',))
    if not cursor.fetchone():
        pwd_hash = bcrypt.hashpw('admin123'.encode('utf_8'), bcrypt.gensalt()).decode('utf_8')
        cursor.execute('INSERT INTO admin (username, password_hash) VALUES (?, ?)', ('admin', pwd_hash))
        print('Admin seeded: admin / admin123')

    conn.commit()
    conn.close()

def run_stmt(sql, params=()):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(sql, params)
    last_id = cursor.lastrowid
    changes = conn.total_changes
    conn.commit()
    conn.close()
    return {'changes': changes, 'lastInsertRowid': last_id}

def get_one(sql, params=()):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(sql, params)
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def get_all(sql, params=()):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]
