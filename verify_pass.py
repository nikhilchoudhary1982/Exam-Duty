import sqlite3
import bcrypt
import os

DB_PATH = 'db/invigilation.db'

def verify_admin():
    if not os.path.exists(DB_PATH):
        print(f"Error: Database not found at {DB_PATH}")
        return

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute('SELECT * FROM admin WHERE username = ?', ('admin',))
    admin = cursor.fetchone()
    conn.close()

    if not admin:
        print("Admin user not found in database.")
        return

    print(f"Admin found: {admin['username']}")
    print(f"Stored Hash: {admin['password_hash']}")
    
    password = "admin123"
    if bcrypt.checkpw(password.encode('utf_8'), admin['password_hash'].encode('utf_8')):
        print(f"Password verification SUCCESS for '{password}'")
    else:
        print(f"Password verification FAILED for '{password}'")

if __name__ == '__main__':
    verify_admin()
