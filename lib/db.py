import os
import re
import sqlite3
from collections.abc import Iterable
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import quote

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = os.getenv("LIB_DB_PATH", str(BASE_DIR / "library.db"))


class BookRepository:
    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH):
        self.db_path = Path(db_path)

    @contextmanager
    def _connect(self):
        uri = f"file:{quote(str(self.db_path))}?mode=ro&immutable=1"
        conn = sqlite3.connect(uri, uri=True, timeout=10.0)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        return re.findall(r"\w+", text, flags=re.UNICODE)

    def _build_multi_fts_query(
        self,
        q: str = "",
        author: str = "",
        title: str = "",
        series: str = "",
        genre: str = "",
    ) -> str:
        parts = []

        # Общий поиск по всем полям сразу (для OPDS и быстрого поиска)
        for token in self._tokenize(q):
            parts.append(f"{token}*")

        # Точечный поиск по конкретным колонкам FTS5
        field_map = {
            "author": author,
            "title": title,
            "series": series,
            "genre": genre,
        }
        for col, val in field_map.items():
            tokens = self._tokenize(val)
            if tokens:
                col_expr = " ".join(f"{col}:{t}*" for t in tokens)
                parts.append(f"({col_expr})")

        return " AND ".join(parts)

    # --- ЗАПИСЬ / ПЕРЕСБОРКА БАЗЫ ---

    def rebuild_database(self, records: Iterable[tuple], batch_size: int = 20_000) -> int:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self.db_path.with_suffix(".db.tmp")
        if tmp_path.exists():
            tmp_path.unlink()

        conn = sqlite3.connect(tmp_path)
        cur = conn.cursor()

        cur.executescript("""
            PRAGMA journal_mode = OFF;
            PRAGMA synchronous = OFF;
            PRAGMA cache_size = -100000;
            PRAGMA temp_store = MEMORY;

            CREATE TABLE books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                author TEXT,
                title TEXT,
                series TEXT,
                serno TEXT,
                genre TEXT,
                archive TEXT,
                file TEXT,
                ext TEXT,
                size INTEGER,
                lang TEXT,
                date TEXT
            );

            CREATE VIRTUAL TABLE books_fts USING fts5(
                author, title, series, genre,
                content='books',
                content_rowid='id',
                tokenize='unicode61 remove_diacritics 2'
            );
        """)

        insert_sql = """
            INSERT INTO books (author, title, series, serno, genre, archive, file, ext, size, lang, date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """

        batch = []
        total = 0

        for record in records:
            batch.append(record)
            if len(batch) >= batch_size:
                cur.executemany(insert_sql, batch)
                total += len(batch)
                batch.clear()

        if batch:
            cur.executemany(insert_sql, batch)
            total += len(batch)

        cur.executescript("""
            INSERT INTO books_fts(books_fts) VALUES('rebuild');
            CREATE INDEX idx_books_author ON books(author);
            CREATE INDEX idx_books_series ON books(series);
            PRAGMA journal_mode = WAL;
            PRAGMA synchronous = NORMAL;
        """)
        conn.commit()
        conn.close()

        os.replace(tmp_path, self.db_path)
        return total

    # --- ЧТЕНИЕ И ПОИСК ---

    def count_books(self) -> int:
        with self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) FROM books").fetchone()
            return row[0] if row else 0

    def get_by_id(self, book_id: int) -> dict | None:
        sql = """
            SELECT id, author, title, series, serno, genre, archive, file, ext, size, lang, date
            FROM books
            WHERE id = ?
        """
        with self._connect() as conn:
            row = conn.execute(sql, (book_id,)).fetchone()
            return dict(row) if row else None

    def search(
        self,
        query: str = "",
        author: str = "",
        title: str = "",
        series: str = "",
        genre: str = "",
        ext: str = "",
        limit: int = 30,
        offset: int = 0,
    ) -> list[dict]:
        fts_q = self._build_multi_fts_query(
            q=query, author=author, title=title, series=series, genre=genre
        )
        ext = ext.strip().lower()

        if not fts_q and not ext:
            return []

        where_clauses = []
        params: list = []

        if fts_q:
            where_clauses.append("books_fts MATCH ?")
            params.append(fts_q)

        if ext:
            where_clauses.append("LOWER(b.ext) = ?")
            params.append(ext)

        where_sql = " AND ".join(where_clauses)

        if fts_q:
            sql = f"""
                SELECT b.id, b.author, b.title, b.series, b.serno, b.genre, b.ext, b.size, b.lang, b.date
                FROM books_fts f
                JOIN books b ON b.id = f.rowid
                WHERE {where_sql}
                ORDER BY bm25(books_fts, 2.0, 3.0, 1.5, 1.0)
                LIMIT ? OFFSET ?
            """
        else:
            sql = f"""
                SELECT b.id, b.author, b.title, b.series, b.serno, b.genre, b.ext, b.size, b.lang, b.date
                FROM books b
                WHERE {where_sql}
                ORDER BY b.id DESC
                LIMIT ? OFFSET ?
            """

        params.extend([limit, offset])
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [dict(r) for r in rows]

    def get_recent(self, limit: int = 30, offset: int = 0) -> list[dict]:
        sql = """
            SELECT id, author, title, series, serno, genre, ext, size, lang, date
            FROM books
            ORDER BY id DESC
            LIMIT ? OFFSET ?
        """
        with self._connect() as conn:
            rows = conn.execute(sql, (limit, offset)).fetchall()
            return [dict(r) for r in rows]

    def get_author_letters(self) -> list[dict]:
        sql = """
            SELECT UPPER(SUBSTR(TRIM(author), 1, 1)) AS letter, COUNT(DISTINCT author) AS cnt
            FROM books
            WHERE author IS NOT NULL AND TRIM(author) != ''
            GROUP BY letter
            ORDER BY letter
        """
        with self._connect() as conn:
            return [dict(r) for r in conn.execute(sql).fetchall()]

    def get_authors_by_letter(self, letter: str, limit: int = 50, offset: int = 0) -> list[dict]:
        sql = """
            SELECT author AS name, COUNT(*) AS cnt
            FROM books
            WHERE UPPER(SUBSTR(TRIM(author), 1, 1)) = UPPER(?)
            GROUP BY author
            ORDER BY author
            LIMIT ? OFFSET ?
        """
        with self._connect() as conn:
            return [dict(r) for r in conn.execute(sql, (letter, limit, offset)).fetchall()]

    def get_books_by_author(self, author: str, limit: int = 50, offset: int = 0) -> list[dict]:
        sql = """
            SELECT id, author, title, series, serno, genre, ext, size, lang, date
            FROM books
            WHERE author = ?
            ORDER BY series, CAST(serno AS INTEGER), title
            LIMIT ? OFFSET ?
        """
        with self._connect() as conn:
            return [dict(r) for r in conn.execute(sql, (author, limit, offset)).fetchall()]

    def get_series_letters(self) -> list[dict]:
        sql = """
            SELECT UPPER(SUBSTR(TRIM(series), 1, 1)) AS letter, COUNT(DISTINCT series) AS cnt
            FROM books
            WHERE series IS NOT NULL AND TRIM(series) != ''
            GROUP BY letter
            ORDER BY letter
        """
        with self._connect() as conn:
            return [dict(r) for r in conn.execute(sql).fetchall()]

    def get_series_by_letter(self, letter: str, limit: int = 50, offset: int = 0) -> list[dict]:
        sql = """
            SELECT series AS name, COUNT(*) AS cnt
            FROM books
            WHERE UPPER(SUBSTR(TRIM(series), 1, 1)) = UPPER(?)
            GROUP BY series
            ORDER BY series
            LIMIT ? OFFSET ?
        """
        with self._connect() as conn:
            return [dict(r) for r in conn.execute(sql, (letter, limit, offset)).fetchall()]

    def get_books_by_series(self, series: str, limit: int = 50, offset: int = 0) -> list[dict]:
        sql = """
            SELECT id, author, title, series, serno, genre, ext, size, lang, date
            FROM books
            WHERE series = ?
            ORDER BY CAST(serno AS INTEGER), title
            LIMIT ? OFFSET ?
        """
        with self._connect() as conn:
            return [dict(r) for r in conn.execute(sql, (series, limit, offset)).fetchall()]
