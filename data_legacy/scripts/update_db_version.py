#!/usr/bin/env python3

"""
scripts/update_db_version.py
Automated Database Schema Versioning & SemVer Incrementor script.
Updates `sys_schema_version` with validated Semantic Versions upon production tag releases.
"""

import argparse
import os
import sys
from datetime import datetime
import semver
from sqlalchemy import (
    Column,
    DateTime,
    Integer,
    MetaData,
    String,
    Table,
    create_engine,
    select,
    desc,
    inspect,
)

metadata = MetaData()

sys_schema_version = Table(
    "sys_schema_version",
    metadata,
    Column("version_id", Integer, primary_key=True, autoincrement=True),
    Column("version_number", String(50), nullable=False),
    Column("migration_name", String(255), nullable=False),
    Column("applied_at", DateTime, default=datetime.utcnow, nullable=False),
)


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Automatically increment and record SemVer in database."
    )
    parser.add_argument(
        "--tag",
        type=str,
        help="Git release tag (e.g., 'v2.1.0'). If provided, overrides auto-increment.",
        default=os.getenv("RELEASE_TAG"),
    )
    parser.add_argument(
        "--db-url",
        type=str,
        default=os.getenv("DATABASE_URL", "sqlite:///mock_data.db"),
        help="Target database connection URL.",
    )
    parser.add_argument(
        "--increment-part",
        type=str,
        choices=["patch", "minor", "major"],
        default="patch",
        help="SemVer part to increment if no tag is provided (default: patch).",
    )
    parser.add_argument(
        "--migration-name",
        type=str,
        default="Production Tagged Release Migration",
        help="Description / name of the schema migration.",
    )
    return parser.parse_args()


def get_current_db_version(engine) -> str:
    """Retrieves the latest recorded version string from sys_schema_version table."""
    inspector = inspect(engine)
    if not inspector.has_table("sys_schema_version"):
        # Create table if missing
        metadata.create_all(engine)
        return "0.0.0"

    with engine.connect() as conn:
        stmt = (
            select(sys_schema_version.c.version_number)
            .order_by(desc(sys_schema_version.c.version_id))
            .limit(1)
        )
        result = conn.execute(stmt).fetchone()

        if result and result[0]:
            clean_ver = result[0].lstrip("v")
            return clean_ver
        return "0.0.0"


def determine_next_version(
    current_ver_str: str, raw_tag: str | None, inc_part: str
) -> str:
    """Calculates the target version string using semver validation or incrementing."""
    if raw_tag:
        cleaned_tag = raw_tag.strip().lstrip("v")
        try:
            parsed = semver.Version.parse(cleaned_tag)
            return f"v{parsed}"
        except ValueError as err:
            print(f"[Warning] Provided tag '{raw_tag}' is not strict SemVer: {err}")
            return f"v{cleaned_tag}"

    # Auto-increment based on previous DB version
    try:
        current_semver = semver.Version.parse(current_ver_str.lstrip("v"))
        if inc_part == "major":
            next_semver = current_semver.bump_major()
        elif inc_part == "minor":
            next_semver = current_semver.bump_minor()
        else:
            next_semver = current_semver.bump_patch()
        return f"v{next_semver}"
    except ValueError:
        print(
            f"[Warning] Could not parse DB version '{current_ver_str}'. Defaulting to v1.0.0"
        )
        return "v1.0.0"


def update_version_in_db(db_url: str, new_version: str, migration_name: str):
    """Inserts a new record into sys_schema_version table."""
    engine = create_engine(db_url)

    # Ensure table exists
    metadata.create_all(engine)

    with engine.begin() as conn:
        stmt = sys_schema_version.insert().values(
            version_number=new_version,
            migration_name=migration_name,
            applied_at=datetime.utcnow(),
        )
        conn.execute(stmt)

    print(
        f"✅ Successfully updated database '{db_url}' schema version to: {new_version}"
    )


def main():
    args = parse_arguments()
    engine = create_engine(args.db_url)

    current_version = get_current_db_version(engine)
    print(f"ℹ️ Current Database Version: v{current_version.lstrip('v')}")

    target_version = determine_next_version(
        current_version, args.tag, args.increment - part
    )
    print(f"🚀 Updating Database Schema Version to: {target_version}")

    update_version_in_db(args.db_url, target_version, args.migration_name)


if __name__ == "__main__":
    main()
