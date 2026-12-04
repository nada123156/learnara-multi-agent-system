"""Create the first Admin account (there is no public sign-up).

    cd backend
    python -m app.scripts.create_admin --email admin@learnara.com --name "Admin" --create-tables

Use --create-tables only in local development. In production, tables come from Alembic migrations.
"""
import argparse
import getpass
import sys

import app.models  # noqa: F401  (registers all tables on Base.metadata)
from app.auth.roles import Role
from app.core.database import Base, SessionLocal, engine
from app.core.security import password_policy_errors
from app.services.auth.user_service import create_user


def main() -> int:
    parser = argparse.ArgumentParser(description="Create an Admin user")
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--create-tables", action="store_true", help="development only")
    args = parser.parse_args()

    if args.create_tables:
        Base.metadata.create_all(engine)

    password = getpass.getpass("Password: ")
    if password != getpass.getpass("Repeat password: "):
        print("Passwords do not match.")
        return 1
    errors = password_policy_errors(password)
    if errors:
        print("\n".join(errors))
        return 1

    with SessionLocal() as db:
        user, _ = create_user(db, email=args.email, full_name=args.name, role=Role.ADMIN, password=password)
        user.credential.must_change_password = False  # the admin just chose it themselves
        db.commit()
        print(f"Admin created: {user.email} (id={user.id})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
