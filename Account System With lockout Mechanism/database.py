## File: `database.py`
import sqlite3
import time
import bcrypt

DB_NAME = "users.db"

def get_conn():
    return sqlite3.connect(DB_NAME)

# Initialize DB
def init_db():
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash BLOB NOT NULL,
            failed_attempts INTEGER DEFAULT 0,
            is_locked INTEGER DEFAULT 0,
            lock_until INTEGER DEFAULT NULL
        )
    ''')
    conn.commit()
    conn.close()

# Register a user (returns True on success, False if username exists)
def register_user(username, password):
    conn = get_conn()
    cursor = conn.cursor()
    password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
    try:
        cursor.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)", (username, password_hash))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

# Find user (returns row or None)
def find_user(username):
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, password_hash, failed_attempts, is_locked, lock_until FROM users WHERE username=?", (username,))
    row = cursor.fetchone()
    conn.close()
    return row

# Update failed attempts
def set_failed_attempts(user_id, attempts):
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET failed_attempts=? WHERE id=?", (attempts, user_id))
    conn.commit()
    conn.close()

# Lock account optionally for a duration (seconds)
def lock_account(user_id, duration_seconds=None):
    conn = get_conn()
    cursor = conn.cursor()
    if duration_seconds:
        lock_until = int(time.time()) + int(duration_seconds)
        cursor.execute("UPDATE users SET is_locked=1, lock_until=? WHERE id=?", (lock_until, user_id))
    else:
        cursor.execute("UPDATE users SET is_locked=1 WHERE id=?", (user_id,))
    conn.commit()
    conn.close()

# Unlock account (admin/manual)
def unlock_account(user_id):
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET is_locked=0, failed_attempts=0, lock_until=NULL WHERE id=?", (user_id,))
    conn.commit()
    conn.close()

# Validate login
def validate_login(username, password, max_attempts=3, lock_duration_seconds=300):
    row = find_user(username)
    if not row:
        return False, 'user_not_found'

    user_id, username, password_hash, failed_attempts, is_locked, lock_until = row
    now = int(time.time())

    # Auto-unlock if lock_until passed
    if is_locked:
        if lock_until and now >= lock_until:
            unlock_account(user_id)
            is_locked = 0
            failed_attempts = 0
        else:
            return False, 'account_locked'

    if bcrypt.checkpw(password.encode('utf-8'), password_hash):
        set_failed_attempts(user_id, 0)
        return True, 'ok'
    else:
        failed_attempts = (failed_attempts or 0) + 1
        set_failed_attempts(user_id, failed_attempts)
        if failed_attempts >= max_attempts:
            lock_account(user_id, lock_duration_seconds)
            return False, 'account_locked'
        else:
            attempts_left = max_attempts - failed_attempts
            return False, f'invalid_password:{attempts_left}'