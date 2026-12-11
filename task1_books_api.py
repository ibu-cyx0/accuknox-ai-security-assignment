import json
import sqlite3
import urllib.request
import urllib.error

API_URL = "https://openlibrary.org/subjects/cybersecurity.json?limit=8"
DB_PATH = "books.db"

# Fallback sample used only if the machine has no internet access
FALLBACK_BOOKS = [
    {"title": "The Cuckoo's Egg", "author": "Clifford Stoll", "publication_year": 1989},
    {"title": "Practical Malware Analysis", "author": "Michael Sikorski", "publication_year": 2012},
    {"title": "Blue Team Handbook: Incident Response Edition", "author": "Don Murdoch", "publication_year": 2014},
    {"title": "Applied Network Security Monitoring", "author": "Chris Sanders", "publication_year": 2013},
    {"title": "The Web Application Hacker's Handbook", "author": "Dafydd Stuttard", "publication_year": 2011},
]


def fetch_books(url: str) -> list[dict]:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Python-Book-Fetcher/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        books = []
        for work in payload.get("works", []):
            authors = work.get("authors") or []
            author_name = authors[0].get("name", "Unknown") if authors else "Unknown"
            books.append({
                "title": work.get("title", "Untitled").strip(),
                "author": author_name.strip(),
                "publication_year": work.get("first_publish_year"),
            })
        return books
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as err:
        print(f"[Notice] Live API unreachable ({err}); using documented fallback dataset.")
        return FALLBACK_BOOKS


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            publication_year INTEGER,
            UNIQUE(title, author)
        )
        """
    )
    conn.commit()


def store_books(conn: sqlite3.Connection, books: list[dict]) -> int:
    inserted = 0
    for b in books:
        cur = conn.execute(
            """
            INSERT OR IGNORE INTO books (title, author, publication_year)
            VALUES (?, ?, ?)
            """,
            (b["title"], b["author"], b["publication_year"]),
        )
        inserted += cur.rowcount
    conn.commit()
    return inserted


def display_books(conn: sqlite3.Connection) -> None:
    rows = conn.execute(
        "SELECT id, title, author, publication_year FROM books ORDER BY id"
    ).fetchall()
    print(f"\n{'ID':<4} {'Title':<48} {'Author':<22} {'Year'}")
    print("-" * 84)
    for row_id, title, author, year in rows:
        short_title = (title[:45] + "...") if len(title) > 48 else title
        short_author = (author[:19] + "...") if len(author) > 22 else author
        print(f"{row_id:<4} {short_title:<48} {short_author:<22} {year or 'N/A'}")


def main() -> None:
    books = fetch_books(API_URL)
    with sqlite3.connect(DB_PATH) as conn:
        init_db(conn)
        added = store_books(conn, books)
        print(f"Fetched {len(books)} books, inserted {added} new row(s) into {DB_PATH}.")
        display_books(conn)


if __name__ == "__main__":
    main()
