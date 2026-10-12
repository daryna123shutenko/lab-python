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


def check_access(username, resource_name, resource_level):
    if username not in users:
        return "DENY", "User not found"

    if username in blocked_users:
        return "DENY", "User is blocked"

    user = users[username]

    if not user["active"]:
        return "DENY", "Account inactive"

    if user["clearance"] >= resource_level:
        return "ALLOW", ""

    return "DENY", "Insufficient clearance"


def main():
    print("Система контролю доступу")
    print("Студентка:", STUDENT_NAME)
    print("Варіант:", VARIANT_NUMBER)

    print("\nСписок ресурсів:")

    for name, level in resources:
        print(f"{name}: {security_levels[level - 1]}")

    print("\nРезультати перевірки доступу:")

    for username in list(users) + ["unknown_user"]:
        for resource_name, resource_level in resources:
            result, reason = check_access(
                username,
                resource_name,
                resource_level,
            )

            if reason:
                print(
                    f"user={username} resource={resource_name} "
                    f"-> {result} ({reason})"
                )
            else:
                print(
                    f"user={username} resource={resource_name} "
                    f"-> {result}"
                )


if __name__ == "__main__":
    main()