## File: `main.py`
import getpass
import time

from database import init_db, register_user, validate_login, find_user, unlock_account  

MAX_ATTEMPTS = 3
LOCK_DURATION_SECONDS = 60 * 5  # 5 minutes default lock
ADMIN_PASSWORD = "admin123"  # Change this in production!


def prompt_password(confirm=False):
    pw = getpass.getpass('Password: ')
    if confirm:
        pw2 = getpass.getpass('Confirm password: ')
        if pw != pw2:
            print('Passwords do not match.')
            return None
    return pw


def register_flow():
    username = input('Choose username: ').strip()
    if not username:
        print('Username required.')
        return
    pw = prompt_password(confirm=True)
    if not pw:
        return
    ok = register_user(username, pw)
    if ok:
        print(f"User '{username}' registered.")
    else:
        print('Username already exists.')


def login_flow():
    username = input('Username: ').strip()
    pw = getpass.getpass('Password: ')
    ok, reason = validate_login(username, pw, max_attempts=MAX_ATTEMPTS, lock_duration_seconds=LOCK_DURATION_SECONDS)
    if ok:
        print('Login successful!')
    else:
        if reason == 'user_not_found':
            print('No such user.')
        elif reason == 'account_locked':
            row = find_user(username)
            if row:
                lock_until = row[5]
                if lock_until:
                    secs = max(0, lock_until - int(time.time()))
                    print(f'Account is locked. Auto-unlock in {secs} seconds.')
                else:
                    print('Account is locked.')
            else:
                print('Account is locked.')
        elif reason.startswith('invalid_password'):
            attempts_left = reason.split(':', 1)[1]
            print(f'Invalid password. Attempts left: {attempts_left}')
        else:
            print('Login failed.')


def admin_unlock_flow():
    admin_pw = getpass.getpass('Enter admin password: ')
    if admin_pw != ADMIN_PASSWORD:
        print('Incorrect admin password.')
        return

    username = input('Enter username to unlock: ').strip()
    row = find_user(username)
    if not row:
        print('No such user.')
        return
    unlock_account(row[0])
    print(f"User '{username}' unlocked.")


def main():
    init_db()
    while True:
        print('\n1) Register\n2) Login\n3) Admin: Unlock user\n4) Exit')
        choice = input('Choose:').strip()
        if choice == '1':
            register_flow()
        elif choice == '2':
            login_flow()
        elif choice == '3':
            admin_unlock_flow()
        elif choice == '4':
            print('Bye!')
            break
        else:
            print('Invalid choice.')

if __name__ == '__main__':
    main()
