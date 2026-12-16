import io
import os
import re
import zipfile
from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from lib.db import BookRepository
from lib.genres import GROUPED_GENRES, format_genres
from lib.opds import router as opds_router
from lib.reader import load_book_pages

BASE_DIR = Path(__file__).resolve().parent
BOOKS_DIR = Path(os.getenv("LIB_BOOKS_DIR", str(BASE_DIR / "archives")))

app = FastAPI(title="PyHomeLib")
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
app.include_router(opds_router)

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
templates.env.filters["human_genres"] = format_genres
repo = BookRepository()


@app.get("/", response_class=HTMLResponse)
def index(
    request: Request,
    author: str = Query(""),
    title: str = Query(""),
    series: str = Query(""),
    genre: str = Query(""),
    ext: str = Query(""),
):
    filters = {
        "author": author.strip(),
        "title": title.strip(),
        "series": series.strip(),
        "genre": genre.strip(),
        "ext": ext.strip(),
    }
    has_query = any(filters.values())
    items = repo.search(**filters, limit=40) if has_query else []

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "items": items,
            "filters": filters,
            "has_query": has_query,
            "total_books": repo.count_books(),
            "grouped_genres": GROUPED_GENRES,
        },
    )


@app.get("/search", response_class=HTMLResponse)
def search_partial(
    request: Request,
    author: str = Query(""),
    title: str = Query(""),
    series: str = Query(""),
    genre: str = Query(""),
    ext: str = Query(""),
    limit: int = Query(40, ge=1, le=100),
):
    filters = {
        "author": author.strip(),
        "title": title.strip(),
        "series": series.strip(),
        "genre": genre.strip(),
        "ext": ext.strip(),
    }
    has_query = any(filters.values())
    items = repo.search(**filters, limit=limit) if has_query else []

    return templates.TemplateResponse(
        request=request,
        name="partials/results.html",
        context={
            "items": items,
            "filters": filters,
            "has_query": has_query,
        },
    )


@app.get("/read/{book_id}", response_class=HTMLResponse)
def read_book(
    request: Request,
    book_id: int,
    page: int = Query(1, ge=1),
    partial: bool = Query(False),
):
    book = repo.get_by_id(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Книга не найдена")

    zip_path = BOOKS_DIR / book["archive"]
    if not zip_path.is_file():
        raise HTTPException(status_code=404, detail=f"Архив не найден: {book['archive']}")

    inner_name = f"{book['file']}.{book['ext']}"
    try:
        parsed = load_book_pages(str(zip_path), inner_name, book["ext"])
    except KeyError:
        raise HTTPException(status_code=404, detail="Файл книги отсутствует в архиве")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    total_pages = parsed["total_pages"]
    current_page = min(max(1, page), total_pages)

    context = {
        "book": book,
        "annotation": parsed["annotation"],
        "page_html": parsed["pages"][current_page - 1],
        "page": current_page,
        "total_pages": total_pages,
    }

    if partial or request.headers.get("HX-Request") == "true":
        return templates.TemplateResponse(
            request=request,
            name="partials/reader_page.html",
            context=context,
        )

    return templates.TemplateResponse(
        request=request,
        name="reader.html",
        context=context,
    )


@app.get("/download/{book_id}")
def download_book(book_id: int):
    book = repo.get_by_id(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    zip_path = BOOKS_DIR / book["archive"]
    if not zip_path.is_file():
        raise HTTPException(status_code=404, detail=f"Archive not found: {book['archive']}")

    inner_name = f"{book['file']}.{book['ext']}"
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            file_bytes = zf.read(inner_name)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"File {inner_name} not found in archive")

    nice_name = f"{book['author']} - {book['title']}".strip(" -")
    nice_name = re.sub(r'[\\/*?:"<>|]', "_", nice_name)[:150] or book["file"]
    download_filename = f"{nice_name}.{book['ext']}"

    headers = {
        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(download_filename)}"
    }
    return StreamingResponse(
        io.BytesIO(file_bytes),
        media_type="application/octet-stream",
        headers=headers,
    )
