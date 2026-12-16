import html
import zipfile
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path


def _local_name(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _extract_text(elem: ET.Element) -> str:
    return "".join(elem.itertext()).strip()


def _parse_fb2_to_blocks(raw_bytes: bytes) -> tuple[str, list[str]]:
    """Извлекает аннотацию и список HTML-абзацев из FB2 XML."""
    root = ET.fromstring(raw_bytes)
    annotation_parts: list[str] = []
    blocks: list[str] = []

    # Ищем аннотацию в заголовке книги
    for elem in root.iter():
        if _local_name(elem.tag) == "annotation":
            for child in elem:
                txt = _extract_text(child)
                if txt:
                    annotation_parts.append(html.escape(txt))
            break

    # Собираем текст только из основного тела книги (игнорируем binary-картинки)
    for body in root:
        if _local_name(body.tag) != "body":
            continue
        if body.attrib.get("name") == "notes":
            continue

        for elem in body.iter():
            tag = _local_name(elem.tag)
            if tag == "title":
                txt = _extract_text(elem)
                if txt:
                    blocks.append(f"<h3>{html.escape(txt)}</h3>")
            elif tag == "subtitle":
                txt = _extract_text(elem)
                if txt:
                    blocks.append(f"<h4>{html.escape(txt)}</h4>")
            elif tag == "epigraph":
                txt = _extract_text(elem)
                if txt:
                    blocks.append(f"<blockquote>{html.escape(txt)}</blockquote>")
            elif tag == "p":
                txt = _extract_text(elem)
                if txt:
                    blocks.append(f"<p>{html.escape(txt)}</p>")
            elif tag == "empty-line":
                blocks.append("<div class='spacer'></div>")

    annotation = " ".join(annotation_parts)
    return annotation, blocks


def _parse_txt_to_blocks(raw_bytes: bytes) -> tuple[str, list[str]]:
    for enc in ("utf-8", "cp1251", "koi8-r"):
        try:
            text = raw_bytes.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        text = raw_bytes.decode("utf-8", errors="replace")

    blocks = [
        f"<p>{html.escape(line.strip())}</p>"
        for line in text.splitlines()
        if line.strip()
    ]
    return "", blocks


def _paginate_blocks(blocks: list[str], chars_per_page: int = 4500) -> list[str]:
    pages: list[str] = []
    current_chunk: list[str] = []
    current_len = 0

    for block in blocks:
        block_len = len(block)
        if current_chunk and current_len + block_len > chars_per_page:
            pages.append("\n".join(current_chunk))
            current_chunk = [block]
            current_len = block_len
        else:
            current_chunk.append(block)
            current_len += block_len

    if current_chunk:
        pages.append("\n".join(current_chunk))

    return pages or ["<p>Текст книги пуст.</p>"]


@lru_cache(maxsize=16)
def load_book_pages(zip_path_str: str, inner_name: str, ext: str) -> dict:
    """Читает книгу из ZIP, парсит и возвращает аннотацию + разбитые страницы."""
    zip_path = Path(zip_path_str)
    with zipfile.ZipFile(zip_path, "r") as zf:
        raw_bytes = zf.read(inner_name)

    ext = ext.lower()
    if ext == "fb2":
        annotation, blocks = _parse_fb2_to_blocks(raw_bytes)
    elif ext == "txt":
        annotation, blocks = _parse_txt_to_blocks(raw_bytes)
    else:
        raise ValueError(f"Онлайн-чтение пока не поддерживается для формата .{ext}")

    pages = _paginate_blocks(blocks)
    return {
        "annotation": annotation,
        "pages": pages,
        "total_pages": len(pages),
    }
