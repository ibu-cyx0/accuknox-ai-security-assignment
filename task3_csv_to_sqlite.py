import csv
import sqlite3
from pathlib import Path

CSV_PATH = Path("users.csv")
DB_PATH = Path("users.db")


def import_users_from_csv(csv_path: Path, db_path: Path) -> tuple[int, int]:
    inserted = 0
    skipped = 0

    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                role TEXT
            )
            """
        )

        with csv_path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for line_num, row in enumerate(reader, start=2):
                name = (row.get("name") or "").strip()
                email = (row.get("email") or "").strip().lower()
                role = (row.get("role") or "").strip() or "Unassigned"

                if not name or "@" not in email:
                    print(f"[Line {line_num}] Skipped invalid row: {row}")
                    skipped += 1
                    continue

                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO users (name, email, role)
                    VALUES (?, ?, ?)
                    """,
                    (name, email, role),
                )
                if cur.rowcount == 1:
                    inserted += 1
                else:
                    skipped += 1

        conn.commit()

    return inserted, skipped


def main() -> None:
    inserted, skipped = import_users_from_csv(CSV_PATH, DB_PATH)
    print(f"CSV import complete: {inserted} inserted, {skipped} skipped.")

    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute("SELECT id, name, email, role FROM users ORDER BY id").fetchall()
        for row in rows:
            print(row)


if __name__ == "__main__":
    main()
