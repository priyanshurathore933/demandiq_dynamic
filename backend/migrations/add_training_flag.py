"""
Migration: Add is_training_data column to sales and sale_items tables.

Safe to run multiple times — checks for column existence first.
Run this before starting the Flask app after pulling this update.

Usage:
    cd backend
    python migrations/add_training_flag.py
"""
import sqlite3
import os
import sys

# Locate the database file
DB_PATHS = [
    os.path.join(os.path.dirname(__file__), '..', 'instance', 'demandiq.db'),
    os.path.join(os.path.dirname(__file__), '..', 'demandiq.db'),
]

def find_db():
    for path in DB_PATHS:
        norm = os.path.normpath(path)
        if os.path.exists(norm):
            return norm
    return None

def column_exists(cursor, table, column):
    cursor.execute(f"PRAGMA table_info({table})")
    return any(row[1] == column for row in cursor.fetchall())

def run_migration():
    db_file = find_db()
    if not db_file:
        print("❌  Could not find demandiq.db — checked:")
        for p in DB_PATHS:
            print(f"    {os.path.normpath(p)}")
        sys.exit(1)

    print(f"Database: {db_file}")
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()

    changes = 0

    # ── sales table ──────────────────────────────────────────────────────────
    if not column_exists(cursor, 'sales', 'is_training_data'):
        print("Adding is_training_data to 'sales' table ...")
        cursor.execute(
            "ALTER TABLE sales ADD COLUMN is_training_data BOOLEAN NOT NULL DEFAULT 0"
        )
        changes += 1
        print("    Done.")
    else:
        print("   'sales.is_training_data' already exists — skipping.")

    # ── sale_items table ─────────────────────────────────────────────────────
    if not column_exists(cursor, 'sale_items', 'is_training_data'):
        print("Adding is_training_data to 'sale_items' table ...")
        cursor.execute(
            "ALTER TABLE sale_items ADD COLUMN is_training_data BOOLEAN NOT NULL DEFAULT 0"
        )
        changes += 1
        print("    Done.")
    else:
        print("   'sale_items.is_training_data' already exists — skipping.")

    conn.commit()
    conn.close()

    if changes:
        print(f"\nMigration complete — {changes} column(s) added.")
        print("    All existing rows default to is_training_data = 0 (real business data).")
    else:
        print("\nNothing to do — database is already up-to-date.")

if __name__ == '__main__':
    run_migration()
