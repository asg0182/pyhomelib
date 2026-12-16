from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter, Query, Request
from fastapi.responses import Response
from fastapi.templating import Jinja2Templates

from lib.db import BookRepository

BASE_DIR = Path(__file__).resolve().parent.parent

router = APIRouter(prefix="/opds", tags=["OPDS"])
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
repo = BookRepository()

ATOM_NAV_MIME = "application/atom+xml;profile=opds-catalog;kind=navigation;charset=utf-8"
ATOM_ACQ_MIME = "application/atom+xml;profile=opds-catalog;kind=acquisition;charset=utf-8"
OPDS_ACQ_REL = "http://opds-spec.org" + "/acquisition"
OPDS_NEW_REL = "http://opds-spec.org" + "/sort/new"

EXT_MIME_MAP = {
    "fb2": "application/fb2+xml",
    "epub": "application/epub+zip",
    "pdf": "application/pdf",
    "mobi": "application/x-mobipocket-ebook",
    "djvu": "image/vnd.djvu",
    "txt": "text/plain;charset=utf-8",
}

def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def get_base_url(request: Request) -> str:
    """Возвращает полный базовый URL сервера без завершающего слэша (например, http://192.168.1.107:35112)."""
    return str(request.base_url).rstrip("/")

def enrich_books(rows: list[dict], base_url: str) -> list[dict]:
    for item in rows:
        ext = (item.get("ext") or "").lower()
        item["mime_type"] = EXT_MIME_MAP.get(ext, "application/octet-stream")
        item["download_url"] = f"{base_url}/download/{item['id']}"
    return rows

@router.api_route("", methods=["GET", "HEAD"])
@router.api_route("/", methods=["GET", "HEAD"])
def opds_root(request: Request):
    base = get_base_url(request)
    total = repo.count_books()
    xml = templates.get_template("opds/root.xml").render(
        request=request,
        base_url=base,
        updated=now_iso(),
        total_books=total,
        sort_new_rel=OPDS_NEW_REL
    )
    return Response(content=xml, media_type=ATOM_NAV_MIME)

@router.api_route("/opensearch.xml", methods=["GET", "HEAD"])
def opds_opensearch(request: Request):
    base = get_base_url(request)
    xml = templates.get_template("opds/opensearch.xml").render(
        request=request,
        base_url=base,
    )
    return Response(content=xml, media_type="application/opensearchdescription+xml;charset=utf-8")

@router.api_route("/new", methods=["GET", "HEAD"])
def opds_new(
    request: Request,
    page: int = Query(1, ge=1),
    limit: int = Query(30, ge=1, le=100),
):
    base = get_base_url(request)
    offset = (page - 1) * limit
    rows = repo.get_recent(limit=limit + 1, offset=offset)
    has_next = len(rows) > limit
    items = enrich_books(rows[:limit], base)
    next_url = f"{base}/opds/new?page={page + 1}&limit={limit}" if has_next else None

    xml = templates.get_template("opds/feed.xml").render(
        request=request,
        base_url=base,
        feed_id="urn:pyhomelib:new",
        title="New Arrivals",
        updated=now_iso(),
        self_url=f"{base}/opds/new?page={page}&limit={limit}",
        next_url=next_url,
        items=items,
        acq_rel=OPDS_ACQ_REL
    )
    return Response(content=xml, media_type=ATOM_ACQ_MIME)

@router.api_route("/search", methods=["GET", "HEAD"])
def opds_search(
    request: Request,
    q: str = Query("", description="Search query"),
    page: int = Query(1, ge=1),
    limit: int = Query(30, ge=1, le=100),
):
    base = get_base_url(request)
    q = q.strip()
    offset = (page - 1) * limit
    rows = repo.search(q, limit=limit + 1, offset=offset)
    has_next = len(rows) > limit
    items = enrich_books(rows[:limit], base)

    encoded_q = quote(q)
    next_url = f"{base}/opds/search?q={encoded_q}&page={page + 1}&limit={limit}" if has_next else None

    xml = templates.get_template("opds/feed.xml").render(
        request=request,
        base_url=base,
        feed_id=f"urn:pyhomelib:search:{encoded_q}",
        title=f"Search: {q}",
        updated=now_iso(),
        self_url=f"{base}/opds/search?q={encoded_q}&page={page}&limit={limit}",
        next_url=next_url,
        items=items,
        acq_rel=OPDS_ACQ_REL
    )
    return Response(content=xml, media_type=ATOM_ACQ_MIME)

@router.api_route("/authors", methods=["GET", "HEAD"])
def opds_authors_index(request: Request):
    base = get_base_url(request)
    letters = repo.get_author_letters()
    items = [
        {
            "id": f"urn:pyhomelib:authors:letter:{quote(row['letter'])}",
            "title": row["letter"],
            "subtitle": f"Authors: {row['cnt']}",
            "href": f"{base}/opds/authors/letter?l={quote(row['letter'])}",
            "kind": "navigation",
        }
        for row in letters
    ]
    xml = templates.get_template("opds/nav.xml").render(
        request=request,
        base_url=base,
        feed_id="urn:pyhomelib:authors",
        title="Authors — Alphabetical Index",
        updated=now_iso(),
        self_url=f"{base}/opds/authors",
        next_url=None,
        items=items,
    )
    return Response(content=xml, media_type=ATOM_NAV_MIME)

@router.api_route("/authors/letter", methods=["GET", "HEAD"])
def opds_authors_by_letter(
    request: Request,
    l: str = Query(..., min_length=1, max_length=2),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
):
    base = get_base_url(request)
    offset = (page - 1) * limit
    rows = repo.get_authors_by_letter(l, limit=limit + 1, offset=offset)
    has_next = len(rows) > limit

    items = [
        {
            "id": f"urn:pyhomelib:author:{quote(row['name'])}",
            "title": row["name"],
            "subtitle": f"Books: {row['cnt']}",
            "href": f"{base}/opds/author?name={quote(row['name'])}",
            "kind": "acquisition",
        }
        for row in rows[:limit]
    ]
    encoded_l = quote(l)
    next_url = f"{base}/opds/authors/letter?l={encoded_l}&page={page + 1}&limit={limit}" if has_next else None

    xml = templates.get_template("opds/nav.xml").render(
        request=request,
        base_url=base,
        feed_id=f"urn:pyhomelib:authors:letter:{encoded_l}",
        title=f"Authors: {l.upper()}",
        updated=now_iso(),
        self_url=f"{base}/opds/authors/letter?l={encoded_l}&page={page}&limit={limit}",
        next_url=next_url,
        items=items,
    )
    return Response(content=xml, media_type=ATOM_NAV_MIME)

@router.api_route("/author", methods=["GET", "HEAD"])
def opds_author_books(
    request: Request,
    name: str = Query(..., min_length=1),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
):
    base = get_base_url(request)
    offset = (page - 1) * limit
    rows = repo.get_books_by_author(name, limit=limit + 1, offset=offset)
    has_next = len(rows) > limit
    items = enrich_books(rows[:limit], base)

    encoded_name = quote(name)
    next_url = f"{base}/opds/author?name={encoded_name}&page={page + 1}&limit={limit}" if has_next else None

    xml = templates.get_template("opds/feed.xml").render(
        request=request,
        base_url=base,
        feed_id=f"urn:pyhomelib:author:{encoded_name}",
        title=name,
        updated=now_iso(),
        self_url=f"{base}/opds/author?name={encoded_name}&page={page}&limit={limit}",
        next_url=next_url,
        items=items,
        acq_rel=OPDS_ACQ_REL
    )
    return Response(content=xml, media_type=ATOM_ACQ_MIME)

@router.api_route("/series", methods=["GET", "HEAD"])
def opds_series_index(request: Request):
    base = get_base_url(request)
    letters = repo.get_series_letters()
    items = [
        {
            "id": f"urn:pyhomelib:series:letter:{quote(row['letter'])}",
            "title": row["letter"],
            "subtitle": f"Series: {row['cnt']}",
            "href": f"{base}/opds/series/letter?l={quote(row['letter'])}",
            "kind": "navigation",
        }
        for row in letters
    ]
    xml = templates.get_template("opds/nav.xml").render(
        request=request,
        base_url=base,
        feed_id="urn:pyhomelib:series",
        title="Series — Alphabetical Index",
        updated=now_iso(),
        self_url=f"{base}/opds/series",
        next_url=None,
        items=items,
    )
    return Response(content=xml, media_type=ATOM_NAV_MIME)

@router.api_route("/series/letter", methods=["GET", "HEAD"])
def opds_series_by_letter(
    request: Request,
    l: str = Query(..., min_length=1, max_length=2),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
):
    base = get_base_url(request)
    offset = (page - 1) * limit
    rows = repo.get_series_by_letter(l, limit=limit + 1, offset=offset)
    has_next = len(rows) > limit

    items = [
        {
            "id": f"urn:pyhomelib:series:{quote(row['name'])}",
            "title": row["name"],
            "subtitle": f"Books: {row['cnt']}",
            "href": f"{base}/opds/series/books?name={quote(row['name'])}",
            "kind": "acquisition",
        }
        for row in rows[:limit]
    ]
    encoded_l = quote(l)
    next_url = f"{base}/opds/series/letter?l={encoded_l}&page={page + 1}&limit={limit}" if has_next else None

    xml = templates.get_template("opds/nav.xml").render(
        request=request,
        base_url=base,
        feed_id=f"urn:pyhomelib:series:letter:{encoded_l}",
        title=f"Series: {l.upper()}",
        updated=now_iso(),
        self_url=f"{base}/opds/series/letter?l={encoded_l}&page={page}&limit={limit}",
        next_url=next_url,
        items=items,
    )
    return Response(content=xml, media_type=ATOM_NAV_MIME)

@router.api_route("/series/books", methods=["GET", "HEAD"])
def opds_series_books(
    request: Request,
    name: str = Query(..., min_length=1),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
):
    base = get_base_url(request)
    offset = (page - 1) * limit
    rows = repo.get_books_by_series(name, limit=limit + 1, offset=offset)
    has_next = len(rows) > limit
    items = enrich_books(rows[:limit], base)

    encoded_name = quote(name)
    next_url = f"{base}/opds/series/books?name={encoded_name}&page={page + 1}&limit={limit}" if has_next else None
    
    xml = templates.get_template("opds/feed.xml").render(
        request=request,
        base_url=base,
        feed_id=f"urn:pyhomelib:series:{encoded_name}",
        title=f"Series: {name}",
        updated=now_iso(),
        self_url=f"{base}/opds/series/books?name={encoded_name}&page={page}&limit={limit}",
        next_url=next_url,
        items=items,
        acq_rel=OPDS_ACQ_REL
    )
    return Response(content=xml, media_type=ATOM_ACQ_MIME)
