import argparse
import time
import zipfile
from collections.abc import Iterator
from pathlib import Path

from lib.db import BookRepository

DEFAULT_FIELDS = [
    "AUTHOR", "GENRE", "TITLE", "SERIES", "SERNO",
    "FILE", "SIZE", "LIBID", "DEL", "EXT", "DATE", "LANG"
]


def normalize_authors(raw: str) -> str:
    if not raw:
        return ""
    authors = []
    for item in raw.split(":"):
        item = item.strip()
        if item:
            parts = [p.strip() for p in item.split(",") if p.strip()]
            authors.append(" ".join(parts))
    return ", ".join(authors)


def normalize_genres(raw: str) -> str:
    if not raw:
        return ""
    return ", ".join(g.strip() for g in raw.split(":") if g.strip())


def iter_inpx_records(inpx_path: Path, skip_deleted: bool = True) -> Iterator[tuple]:
    if not inpx_path.is_file():
        raise FileNotFoundError(f"INPX file not found: {inpx_path}")

    with zipfile.ZipFile(inpx_path, "r") as zf:
        fields = DEFAULT_FIELDS
        if "structure.info" in zf.namelist():
            raw_struct = zf.read("structure.info").decode("utf-8").strip()
            fields = [f.strip().upper() for f in raw_struct.split(";") if f.strip()]

        for inp_name in [n for n in zf.namelist() if n.endswith(".inp")]:
            default_archive = inp_name[:-4] + ".zip"

            with zf.open(inp_name) as f:
                for raw_line in f:
                    values = raw_line.decode("utf-8", errors="replace").rstrip("\r\n").split("\x04")
                    rec = dict(zip(fields, values))

                    if skip_deleted and rec.get("DEL") == "1":
                        continue

                    archive = rec.get("FOLDER") or rec.get("ARCHIVE") or default_archive
                    if not archive.endswith(".zip"):
                        archive += ".zip"

                    try:
                        size = int(rec.get("SIZE") or 0)
                    except ValueError:
                        size = 0

                    yield (
                        normalize_authors(rec.get("AUTHOR", "")),
                        rec.get("TITLE", "").strip(),
                        rec.get("SERIES", "").strip(),
                        rec.get("SERNO", "").strip(),
                        normalize_genres(rec.get("GENRE", "")),
                        archive,
                        rec.get("FILE", "").strip(),
                        rec.get("EXT", "").strip(),
                        size,
                        rec.get("LANG", "").strip(),
                        rec.get("DATE", "").strip(),
                    )


def parse_args():
    parser = argparse.ArgumentParser(
        description="Import an .inpx book catalog into a fast SQLite FTS5 database."
    )
    parser.add_argument("inpx", type=Path, help="Path to the source .inpx file")
    parser.add_argument(
        "-o", "--output",
        type=Path,
        default=Path("library.db"),
        help="Path to the output SQLite database (default: library.db)",
    )
    parser.add_argument(
        "--include-deleted",
        action="store_true",
        help="Include books marked as deleted (DEL=1) in the index",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=20_000,
        help="Number of records per INSERT batch (default: 20000)",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    start_time = time.perf_counter()

    repo = BookRepository(db_path=args.output)
    records = iter_inpx_records(args.inpx, skip_deleted=not args.include_deleted)
    total = repo.rebuild_database(records, batch_size=args.batch_size)

    print(f"Imported {total:,} books in {time.perf_counter() - start_time:.2f}s -> {args.output}")
