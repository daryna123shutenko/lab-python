import argparse
from datetime import timedelta

from labs.lab02.task1 import Admin, User, UserAccount
from labs.lab02.task2 import analyze


def demo():
    print("=== USER ACCOUNT DEMO ===")

    user = User("daryna", "daryna@example.com")
    user.set_password("DemoPassword123!")
    account = UserAccount(user)

    print("\n1. User information:")
    print(user)

    print("\n2. Login attempts:")
    print("Invalid login:", account.login("daryna", "wrong", "192.168.1.10"))
    print(
        "Successful login:", account.login("daryna", "DemoPassword123!", "192.168.1.10")
    )
    print("Authenticated:", account.is_authenticated())

    print("\n3. Email validation:")
    try:
        user.email = "invalid_email"
    except ValueError as error:
        print("Error:", error)

    user.email = "daryna_new@example.com"
    print("Updated email:", user.email)

    print("\n4. Administrator permissions:")
    admin = Admin("admin", "admin@example.com")
    admin.grant_permission("read_logs")
    admin.grant_permission("manage_users")
    print(admin)

    admin.revoke_permission("manage_users")
    print("Manage users:", admin.has_permission("manage_users"))

    print("\n5. Session timeout:")
    account.session.last_activity -= timedelta(seconds=901)
    print("Authenticated:", account.is_authenticated())

    print("\n6. Logout:")
    account.logout()
    print("Authenticated:", account.is_authenticated())

    print("\n7. Audit log:")
    account.audit_log.show_all()


def main():
    parser = argparse.ArgumentParser(description="Cybersecurity Lab 02")

    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("demo")

    arp_parser = subparsers.add_parser("analyze", help="ARP table security audit")

    arp_parser.add_argument("--arp-file", required=True)
    arp_parser.add_argument("--output-json", required=True)
    arp_parser.add_argument("--detect-spoofing", action="store_true")
    arp_parser.add_argument("--log-file", required=True)

    args = parser.parse_args()

    if args.command == "demo":
        demo()

    elif args.command == "analyze":
        raise SystemExit(
            analyze(
                args.arp_file,
                args.output_json,
                args.detect_spoofing,
                args.log_file,
            )
        )


if __name__ == "__main__":
    main()
