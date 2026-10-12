from shared.student import STUDENT_NAME, VARIANT_NUMBER


users = {
    "risk_manager": {
        "role": "risk_analyst",
        "clearance": 4,
        "department": "Risk Management",
        "active": True,
    },
    "business_analyst": {
        "role": "business_analyst",
        "clearance": 2,
        "department": "Business",
        "active": True,
    },
    "legal_counsel": {
        "role": "legal",
        "clearance": 3,
        "department": "Legal",
        "active": True,
    },
    "contractor_dev": {
        "role": "contractor",
        "clearance": 2,
        "department": "Contract",
        "active": True,
    },
    "obsolete_system": {
        "role": "legacy_system",
        "clearance": 1,
        "department": "Legacy",
        "active": False,
    },
}

resources = [
    ("risk_registers", 4),
    ("business_requirements", 2),
    ("legal_documents", 3),
    ("contract_code", 2),
    ("governance_framework", 4),
    ("meeting_minutes", 1),
    ("regulatory_reports", 3),
    ("executive_dashboards", 4),
    ("project_specs", 2),
    ("public_statements", 1),
]

security_levels = (
    "Public",
    "Internal Use",
    "Restricted",
    "Highly Restricted",
)

blocked_users = {
    "obsolete_system",
    "contract_expired",
    "legal_hold",
}


def check_access(username, resource_level):
    if username not in users:
        return False, "User not found"

    if username in blocked_users:
        return False, "User is blocked"

    if not users[username]["active"]:
        return False, "Account inactive"

    if users[username]["clearance"] >= resource_level:
        return True, ""

    return False, "Insufficient clearance"


def run_task2():
    print(f"Завдання 2. Варіант {VARIANT_NUMBER}. {STUDENT_NAME}")

    print("\nРесурси системи:")
    for name, level in resources:
        print(f"{name:<28} | {security_levels[level - 1]}")

    print("\nПеревірка доступу:")

    for username in list(users) + ["unknown_user"]:
        for name, level in resources:
            allowed, reason = check_access(username, level)

            if allowed:
                print(f"user={username} resource={name} -> ALLOW")
            else:
                print(
                    f"user={username} resource={name} -> DENY ({reason})"
                )


if __name__ == "__main__":
    run_task2()