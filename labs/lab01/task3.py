import csv
import hashlib
import json
from datetime import datetime
from functools import wraps
from pathlib import Path

from shared.student import STUDENT_NAME, GROUP_NAME, VARIANT_NUMBER


MIN_PASSWORD_LENGTH = 12
SALT = str(VARIANT_NUMBER).zfill(5)

DATA_FOLDER = Path(__file__).parent / "data"
USERS_FILE = DATA_FOLDER / "users.csv"
LOG_FILE = DATA_FOLDER / "log.json"


class ValidationError(Exception):
    pass


users_to_register = (
    ("alice", "AliceStrong!123"),
    ("bob", "BobSecure#456"),
    ("carol", "CarolSafe@789"),
    ("david", "DavidGuard!321"),
    ("eva", "EvaSecret#654"),
    ("frank", "FrankAccess@987"),
    ("grace", "GraceShield!852"),
    ("henry", "HenryLock#741"),
    ("irene", "IreneStrong@963"),
    ("jack", "JackPrivate!258"),
)

users_db = []


def generate_hash(password: str, salt: str = "00000") -> str:
    if password is None or password == "":
        raise ValueError("Пароль не може бути порожнім")

    if salt is None or salt == "":
        raise ValueError("Сіль не може бути порожньою")

    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError("Пароль коротший за 12 символів")

    value = password + salt
    return hashlib.blake2b(value.encode()).hexdigest()


def create_user(username, password):
    if not username:
        raise ValueError("Логін не може бути порожнім")

    password_hash = generate_hash(password, SALT)
    return username, password_hash


def create_users(users_list):
    DATA_FOLDER.mkdir(parents=True, exist_ok=True)

    with open(USERS_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)

        for username, password in users_list:
            try:
                writer.writerow(create_user(username, password))
            except (ValueError, ValidationError) as error:
                print(f"Помилка реєстрації {username}: {error}")


def read_users():
    result = []

    with open(USERS_FILE, "r", newline="", encoding="utf-8") as file:
        reader = csv.reader(file)

        for row in reader:
            if len(row) == 2:
                result.append((row[0], row[1]))

    return result


def log_event(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        username = args[0] if args else kwargs.get("username", "")
        result = "failure"

        try:
            success = function(*args, **kwargs)
            if success:
                result = "success"
            return success
        finally:
            event = {
                "event": "login",
                "user": username,
                "result": result,
                "timestamp": datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "args": [username],
                "kwargs": {},
            }

            try:
                DATA_FOLDER.mkdir(parents=True, exist_ok=True)

                if LOG_FILE.exists():
                    with open(LOG_FILE, "r", encoding="utf-8") as file:
                        try:
                            events = json.load(file)
                            if not isinstance(events, list):
                                events = [events]
                        except json.JSONDecodeError:
                            events = []
                else:
                    events = []

                events.append(event)

                with open(LOG_FILE, "w", encoding="utf-8") as file:
                    json.dump(events, file, indent=4, ensure_ascii=False)

            except (OSError, IOError, PermissionError) as error:
                print(f"Помилка запису журналу: {error}")

    return wrapper


@log_event
def login(username: str, password: str) -> bool:
    if not username or not password:
        raise ValueError("Логін і пароль не можуть бути порожніми")

    password_hash = generate_hash(password, SALT)

    for saved_username, saved_hash in users_db:
        if (
            username == saved_username
            and password_hash == saved_hash
        ):
            return True

    return False


def main():
    global users_db

    print("Безпечна реєстрація користувачів")
    print("Студентка:", STUDENT_NAME)
    print("Група:", GROUP_NAME)
    print("Варіант:", VARIANT_NUMBER)
    print("Алгоритм хешування: BLAKE2b")
    print("Персональна сіль:", SALT)

    try:
        create_users(users_to_register)
        users_db = read_users()

        print("\nБаза користувачів:")
        print(f"{'Логін':<12}Хеш пароля")

        for username, password_hash in users_db:
            print(f"{username:<12}{password_hash}")

        print("\nПеревірка входу:")

        try:
            if login("alice", "AliceStrong!123"):
                print("alice: вхід успішний")
            else:
                print("alice: неправильний логін або пароль")
        except (ValueError, ValidationError) as error:
            print("Помилка входу:", error)

        try:
            if login("alice", "WrongPassword123"):
                print("Вхід успішний")
            else:
                print("alice: неправильний логін або пароль")
        except (ValueError, ValidationError) as error:
            print("Помилка входу:", error)

    except (FileNotFoundError, PermissionError, IOError, OSError) as error:
        print("Помилка роботи з файлами:", error)
    except (ValueError, ValidationError) as error:
        print("Помилка:", error)


if __name__ == "__main__":
    main()