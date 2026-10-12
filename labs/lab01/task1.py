import random

from shared.student import STUDENT_NAME, VARIANT_NUMBER


passwords = [
    "APT@Detect10n",
    "simple",
    "Red@Team2023",
    "participant",
    "Blue@T3am",
    "common123",
    "Purple@T34m",
    "regular123",
    "Gr33n@Team",
    "normal123",
]

criteria = {
    "min_length": 7,
    "require_digits": True,
    "require_upper": True,
    "require_special": True,
}

forbidden_passwords = {
    "simple",
    "participant",
    "common123",
    "regular123",
    "normal123",
    "test",
}

special_chars = "!@#$%^&*()_+-=[]{}|;:,.<>?/\\\\"


def check_password(password, all_passwords):
    is_unique = all_passwords.count(password) == 1
    has_digit = any(char.isdigit() for char in password)
    has_upper = any(char.isupper() for char in password)
    has_lower = any(char.islower() for char in password)
    has_special = any(char in special_chars for char in password)
    min_length = criteria["min_length"]

    if password in forbidden_passwords or len(password) < min_length:
        return "Заборонений", is_unique

    if not (has_digit or has_upper or has_special or has_lower):
        return "Слабкий", is_unique

    all_criteria = (
        len(password) >= min_length
        and has_digit
        and has_upper
        and has_special
    )

    if all_criteria:
        if len(password) >= min_length + 4 and is_unique:
            return "Дуже сильний", is_unique
        return "Сильний", is_unique

    if has_digit and has_upper and has_special:
        return "Сильний", is_unique

    if has_digit or has_upper or has_special:
        return "Середній", is_unique

    return "Слабкий", is_unique


def run_task1():
    print(f"Завдання 1. Варіант {VARIANT_NUMBER}. {STUDENT_NAME}")

    all_passwords = passwords.copy()

    for _ in range(3):
        index = random.randint(0, len(passwords) - 1)
        all_passwords.append(passwords[index])

    print(f"{'Пароль':<20} | {'Статус':<20} | Унікальний")
    print("-" * 55)

    for password in all_passwords:
        status, unique = check_password(password, all_passwords)
        print(f"{password:<20} | {status:<20} | {unique}")


if __name__ == "__main__":
    run_task1()