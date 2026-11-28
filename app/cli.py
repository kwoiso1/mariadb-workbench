import argparse
import json
import sys

from importlib import import_module
from app.initialize import initialize

def build_parser():
    parser = argparse.ArgumentParser(
        prog="permission-manager",
        description="Manage and reconcile user permissions.",
    )

    parser.add_argument(
        "--implementation",
        choices=["conventional", "native"],
        default="conventional",
    )

    commands = parser.add_subparsers(
        dest="command",
        required=True,
    )

    commands.add_parser("init")

    principal = commands.add_parser("principal")
    principal_commands = principal.add_subparsers(
        dest="principal_action",
        required=True,
    )

    create = principal_commands.add_parser("create")
    create.add_argument("username")

    principal_commands.add_parser("list")

    permissions = commands.add_parser("permissions")
    permission_commands = permissions.add_subparsers(
        dest="permission_action",
        required=True,
    )

    set_permissions = permission_commands.add_parser("set")
    set_permissions.add_argument("username")
    set_permissions.add_argument("permission_codes", nargs="+")

    show_permissions = permission_commands.add_parser("show")
    show_permissions.add_argument("username")

    reconcile = commands.add_parser("reconcile")
    reconcile.add_argument("username")

    history = commands.add_parser("history")
    history.add_argument("username")

    commands.add_parser("demo")

    return parser


def print_permissions(title, permissions):
    print(title)

    if not permissions:
        print("  (none)")
        return

    for permission in permissions:
        print(f"  {permission}")


def run_demo(backend):
    print("Resetting demonstration data...")
    backend.reset_demo()

    print("\nBEFORE RECONCILIATION")
    state = backend.show_permissions("alice")

    print_permissions("DESIRED", state["desired"])
    print_permissions("CURRENT", state["effective"])

    print("\nRECONCILING...")
    result = backend.reconcile("alice")

    print("\nGRANTED")
    for row in result["added"]:
        print(f"  + {row['permission_code']}")

    print("\nREVOKED")
    for row in result["removed"]:
        print(f"  - {row['permission_code']}")

    print("\nUNCHANGED")
    for permission in result["unchanged"]:
        print(f"  = {permission}")

    print("\nReconciliation successful.")
    print(f"Audit event: {result['event_id']}")


def main():
    parser = build_parser()
    args = parser.parse_args()

    backend = (
        None
        if args.command == "init"
        else import_module(f"app.{args.implementation}")
    )

    try:
        if args.command == "init":
            initialize(args.implementation)
            print(
                f"{args.implementation.capitalize()} "
                "database initialized successfully."
            )
        elif args.command == "principal":
            if args.principal_action == "create":
                result = backend.create_principal(args.username)

                print("Principal created successfully.")
                print(f"ID:       {result['principal_id']}")
                print(f"Username: {result['username']}")

            elif args.principal_action == "list":
                principals = backend.list_principals()

                if not principals:
                    print("No principals found.")

                for principal in principals:
                    print(
                        f"{principal['username']} "
                        f"({principal['principal_id']})"
                    )

        elif args.command == "permissions":
            if args.permission_action == "set":
                result = backend.set_desired_permissions(
                    args.username,
                    args.permission_codes,
                )

                print(
                    f"Desired permissions updated for "
                    f"{result['username']}."
                )
                print_permissions("PERMISSIONS", result["permissions"])

            elif args.permission_action == "show":
                result = backend.show_permissions(args.username)

                print(f"Principal: {result['username']}\n")
                print_permissions("DESIRED", result["desired"])
                print()
                print_permissions("CURRENT", result["effective"])

                print("\nSTATUS")

                for permission in result["desired"]:
                    status = (
                        "OK"
                        if permission in result["effective"]
                        else "MISSING"
                    )
                    print(f"  [{status}] {permission}")

                for permission in result["obsolete"]:
                    print(f"  [OBSOLETE] {permission}")

        elif args.command == "reconcile":
            result = backend.reconcile(args.username)

            print(f"Reconciling permissions for {args.username}...\n")

            print("GRANTED")
            for row in result["added"]:
                print(f"  + {row['permission_code']}")

            print("\nREVOKED")
            for row in result["removed"]:
                print(f"  - {row['permission_code']}")

            print("\nUNCHANGED")
            for permission in result["unchanged"]:
                print(f"  = {permission}")

            print("\nSummary:")
            print(f"  Granted:    {len(result['added'])}")
            print(f"  Revoked:    {len(result['removed'])}")
            print(f"  Unchanged:  {len(result['unchanged'])}")
            print("\nReconciliation successful.")
            print(f"Audit event: {result['event_id']}")

        elif args.command == "history":
            events = backend.get_history(args.username)

            print(f"AUDIT HISTORY: {args.username}\n")

            if not events:
                print("No audit events found.")

            for event in events:
                print(
                    f"#{event['event_id']} "
                    f"{event['created_at']} "
                    f"{event['action']}"
                )
                print(
                    json.dumps(
                        event["metadata"],
                        indent=2,
                    )
                )
                print()

        elif args.command == "demo":
            run_demo(backend)

    except (ValueError, RuntimeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)

    except Exception as error:
        print(f"Application error: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()