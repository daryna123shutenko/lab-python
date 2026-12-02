import hashlib
import hmac
import os
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

PASSWORD_ITERATIONS = 600_000
SESSION_TIMEOUT_SEC = 900


class User:
    def __init__(self, username, email, role="user"):
        self.username = username
        self.email = email
        self.role = role
        self.active = True
        self.__password_hash = None
        self.__password_salt = None

    @property
    def email(self):
        return self._email

    @email.setter
    def email(self, value):
        pattern = r"[A-Za-z][A-Za-z0-9_]{2,63}@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+"

        if not re.fullmatch(pattern, value):
            raise ValueError("Invalid email address")

        self._email = value

    def set_password(self, password):
        self.__password_salt = os.urandom(16)
        self.__password_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            self.__password_salt,
            PASSWORD_ITERATIONS,
        )

    def check_password(self, password):
        if self.__password_hash is None:
            return False

        password_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            self.__password_salt,
            PASSWORD_ITERATIONS,
        )

        return hmac.compare_digest(self.__password_hash, password_hash)

    def deactivate(self):
        self.active = False

    def __str__(self):
        return (
            f"User: {self.username}, "
            f"Email: {self.email}, "
            f"Role: {self.role}, "
            f"Active: {self.active}"
        )


class Admin(User):
    def __init__(self, username, email, permissions=None):
        super().__init__(username, email, role="admin")
        self.permissions = set(permissions or [])

    def grant_permission(self, permission):
        self.permissions.add(permission)

    def revoke_permission(self, permission):
        self.permissions.discard(permission)

    def has_permission(self, permission):
        return permission in self.permissions

    def __str__(self):
        return f"{super().__str__()}, Permissions: {sorted(self.permissions)}"


class Session:
    def __init__(self, ip):
        self.ip = ip
        self.login_time = datetime.now(UTC)
        self.last_activity = self.login_time

    def touch(self):
        self.last_activity = datetime.now(UTC)

    def is_active(self, timeout_sec):
        if timeout_sec <= 0:
            raise ValueError("Timeout must be positive")

        return datetime.now(UTC) - self.last_activity < timedelta(seconds=timeout_sec)


@dataclass
class AuditEntry:
    timestamp: datetime
    username: str
    action: str


class AuditLog:
    def __init__(self):
        self.records = []

    def add_log(self, username, action):
        self.records.append(
            AuditEntry(
                datetime.now(UTC),
                username,
                action,
            )
        )

    def show_all(self):
        for record in self.records:
            print(
                f"{record.timestamp.isoformat()} | {record.username} | {record.action}"
            )


class UserAccount:
    def __init__(self, user, audit_log=None):
        self.user = user
        self.session = None
        self.audit_log = audit_log if audit_log is not None else AuditLog()

    def login(self, username, password, ip):
        if (
            username == self.user.username
            and self.user.active
            and self.user.check_password(password)
        ):
            self.session = Session(ip)
            self.session.touch()
            self.audit_log.add_log(username, "login_success")
            return True

        self.audit_log.add_log(username, "login_failure")
        return False

    def is_authenticated(self):
        if (
            self.user.active
            and self.session is not None
            and self.session.is_active(SESSION_TIMEOUT_SEC)
        ):
            self.session.touch()
            return True

        return False

    def logout(self):
        self.session = None
        self.audit_log.add_log(self.user.username, "logout")

    def __getitem__(self, key):
        if key not in ("user", "session", "audit_log"):
            raise KeyError(key)

        return getattr(self, key)

    def __setitem__(self, key, value):
        allowed = {
            "user": User,
            "session": (Session, type(None)),
            "audit_log": AuditLog,
        }

        if key not in allowed:
            raise KeyError(key)

        if not isinstance(value, allowed[key]):
            raise TypeError(f"Invalid type for {key}")

        setattr(self, key, value)
