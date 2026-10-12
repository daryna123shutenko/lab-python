import csv
import hashlib
import json
from datetime import datetime
from functools import wraps
from pathlib import Path

from shared.student import GROUP_NAME, STUDENT_NAME, VARIANT_NUMBER


min_password_length = 12
salt = str(VARIANT_NUMBER).zfill(5)

data_folder = Path(__file__).parent / "data"
users_file = data_folder / "users.csv"
log_file = data_folder / "log.json"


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


def generate_hash(password, salt="00000"):
    if not password or not salt:
        raise ValueError("Пароль і сіль не можуть бути порожніми.")

    if len(password) < min_password_length:
        raise ValidationError("Пароль закороткий.")

    text = password + salt
    return hashlib.blake2b(text.encode("utf-8")).hexdigest()


def create_user(username, password):
    if not username:
        raise ValueError("Логін не може бути порожнім.")

    return username, generate_hash(password, salt)


def create_users(users_list):
    data_folder.mkdir(parents=True, exist_ok=True)

    try:
        with open(users_file, "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)

            for username, password in users_list:
                try:
                    writer.writerow(create_user(username, password))
                except (ValueError, ValidationError) as error:
                    print(f"Не вдалося створити {username}: {error}")

    except (FileNotFoundError, PermissionError, IOError) as error:
        print(f"Помилка запису файлу: {error}")
        raise


def read_users():
    users_db = []

    try:
        with open(users_file, "r", newline="", encoding="utf-8") as file:
            reader = csv.reader(file)

            for row in reader:
                if len(row) == 2:
                    users_db.append((row[0], row[1]))

    except (FileNotFoundError, PermissionError, IOError) as error:
        print(f"Помилка читання файлу: {error}")
        raise

    return users_db


def log_event(function):
    @wraps(function)
    def wrapper(username, password):
        result = "failure"

        try:
            success = function(username, password)

            if success:
                result = "success"

            return success

        finally:
            event = {
                "event": "login",
                "user": username or "",
                "result": result,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "args": [],
                "kwargs": {},
            }

            try:
                data_folder.mkdir(parents=True, exist_ok=True)
                events = []

                if log_file.exists():
                    with open(log_file, "r", encoding="utf-8") as file:
                        try:
                            events = json.load(file)

                            if not isinstance(events, list):
                                events = [events]

                        except json.JSONDecodeError:
                            events = []

                events.append(event)

                with open(log_file, "w", encoding="utf-8") as file:
                    json.dump(events, file, indent=2, ensure_ascii=False)

            except (FileNotFoundError, PermissionError, IOError) as error:
                print(f"Помилка запису журналу: {error}")

    return wrapper


def login(username, password):
    if not username or not password:
        raise ValueError("Логін і пароль не можуть бути порожніми.")

    users_db = read_users()

    for saved_username, saved_hash in users_db:
        if saved_username == username:
            try:
                entered_hash = generate_hash(password, salt)
            except ValidationError:
                return False

            return entered_hash == saved_hash

    return False


login = log_event(login)


def main():
    print(f"Завдання 3. Варіант {VARIANT_NUMBER}. {STUDENT_NAME}")
    print(f"Група: {GROUP_NAME}")
    print("Алгоритм хешування: BLAKE2b")
    print(f"Мінімальна довжина пароля: {min_password_length}")
    print(f"Сіль: {salt}")

    try:
        create_users(users_to_register)
        users_db = read_users()

        print("\nБаза користувачів:")
        print(f"{'Логін':<15} | Хеш пароля")
        print("-" * 85)

        for username, password_hash in users_db:
            print(f"{username:<15} | {password_hash}")

        print("\nПеревірка входу:")
        print("Правильний пароль:", login("alice", "AliceStrong!123"))
        print("Неправильний пароль:", login("alice", "WrongPassword123"))
        print("Невідомий користувач:", login("unknown", "UnknownPassword123"))
        print(f"Журнал входів: {log_file}")

    except (
        FileNotFoundError,
        PermissionError,
        IOError,
        ValidationError,
        ValueError,
    ) as error:
        print(f"Помилка: {error}")


if __name__ == "__main__":
    main()