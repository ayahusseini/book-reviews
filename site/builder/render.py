"""Render book/poem/about pages to static HTML using Jinja2."""

from __future__ import annotations

import re
import shutil
from datetime import date, datetime, timezone
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from builder.content import Book, Poem
from builder.extract_quotes import preserve_newlines_as_hard_breaks
from builder.markdown import render_markdown_to_safe_html

NEW_POST_DAYS = 30


BOOKS_URL = "/books/"
POEMS_URL = "/poems/"
ABOUT_URL = "/about/"

_MATH_DELIMITER_RE = re.compile(r"(?<!\\)(\${1,2}).+?(?<!\\)\1", re.DOTALL)


def collect_quotes(books: list[Book]) -> list[dict]:
    """Return [{quote_html, book_title, book_url}] for every book's quotes."""
    quotes = []
    for book in books:
        for quote in book.quotes:
            quotes.append(
                {
                    "quote_html": render_markdown_to_safe_html(
                        preserve_newlines_as_hard_breaks(quote.quote_text)
                    ),
                    "book_title": book.book_title,
                    "book_url": f"/books/{book.book_id}/",
                }
            )
    return quotes


def create_environment(templates_dir: Path, quotes: list[dict]) -> Environment:
    """Create a standalone Jinja2 Environment for rendering templates."""
    env = Environment(
        loader=FileSystemLoader(str(templates_dir)),
        autoescape=select_autoescape(["html"]),
    )
    env.globals["BOOKS_URL"] = BOOKS_URL
    env.globals["POEMS_URL"] = POEMS_URL
    env.globals["ABOUT_URL"] = ABOUT_URL
    env.globals["random_quote"] = bool(quotes)
    env.globals["random_quote_html"] = ""
    env.globals["random_quote_source"] = ""
    return env


def write_page(output_dir: Path, url_path: str, html: str) -> None:
    """Write rendered HTML to output_dir at the given url path.

    '/books/my-book/' is written to output_dir/books/my-book/index.html
    so links without a trailing filename resolve via directory indexes.
    """
    target = output_dir / url_path.strip("/") / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html, encoding="utf-8")


def copy_static_assets(static_dir: Path, output_dir: Path) -> None:
    """Copy every file under static_dir into output_dir/static."""
    shutil.copytree(static_dir, output_dir / "static", dirs_exist_ok=True)


def find_books_with_reviews(books: list[Book]) -> set[str]:
    """Return book_ids that have a review."""
    return {b.book_id for b in books if b.review_markdown}


# --- Date policy -----------------------------------------------------


def _as_date(value: datetime | None) -> date | None:
    """Normalize a tz-aware datetime down to a plain date, or None."""
    return


def book_new_date(book: Book) -> date | None:
    """Get the latest of the book_date_read and the review_created_at."""
    candidates = [
        d
        for d in (book.book_date_read, _as_date(book.review_created_at))
        if d is not None
    ]
    return max(candidates) if candidates else None


def _is_within(as_of: date | None, today: date, days: int) -> bool:
    """Whether as_of falls within the last `days` days of today."""
    return as_of is not None and (today - as_of).days <= days


def find_recently_reviewed_book_ids(
    books: list[Book], today: date
) -> set[str]:
    """Return book_ids that are "new" as of today (see book_new_date)."""
    return {
        b.book_id
        for b in books
        if _is_within(book_new_date(b), today, NEW_POST_DAYS)
    }


def find_recently_created_poem_ids(poems: list[Poem], today: date) -> set[str]:
    """Return poem_ids created within NEW_POST_DAYS of today."""
    return {
        p.poem_id
        for p in poems
        if _is_within(_as_date(p.poem_created_at), today, NEW_POST_DAYS)
    }


def _book_recency_sort_key(book: Book) -> tuple[int, int, str]:
    """Sort key for sort_books_by_recency: most-recently-read first.

    Books with no read date sort last, then alphabetically by title.
    """
    read_date = book.book_date_read
    if read_date is None:
        return (1, 0, book.book_title.lower())
    return (0, -read_date.toordinal(), book.book_title.lower())


def sort_books_by_recency(books: list[Book]) -> list[Book]:
    """Sort books by the read_date, most-recently-read first."""
    return sorted(books, key=_book_recency_sort_key)


def split_books_by_year(
    books: list[Book], first_year: int
) -> tuple[list[tuple[int, list[Book]]], list[Book]]:
    """Split books into year groups and a previous/unread group."""
    by_year: dict[int, list[Book]] = {}
    previous = [
        b
        for b in books
        if not b.book_date_read or b.book_date_read.year < first_year
    ]
    for book in books:
        if book.book_date_read and book.book_date_read.year >= first_year:
            by_year.setdefault(book.book_date_read.year, []).append(book)
    year_groups = [
        (year, sort_books_by_recency(year_books))
        for year, year_books in sorted(by_year.items(), reverse=True)
    ]
    return year_groups, sort_books_by_recency(previous)


def render_book_list_page(
    env: Environment, books: list[Book], today: date
) -> str:
    """Render the /books/ list page."""
    books_by_year, books_previous = split_books_by_year(books, first_year=2026)
    template = env.get_template("books.html")
    return template.render(
        books_by_year=books_by_year,
        books_previous=books_previous,
        has_posts=find_books_with_reviews(books),
        new_book_ids=find_recently_reviewed_book_ids(books, today),
    )


def render_book_detail_page(env: Environment, book: Book) -> str:
    """Render a single /books/<key>/ detail page."""
    review_html = (
        render_markdown_to_safe_html(book.review_markdown)
        if book.review_markdown
        else None
    )
    template = env.get_template("book_detail.html")
    return template.render(
        book=book,
        review_html=review_html,
        has_math=bool(
            book.review_markdown
            and _MATH_DELIMITER_RE.search(book.review_markdown)
        ),
    )


def _poem_recency_sort_key(poem: Poem) -> datetime:
    """Sort key for render_poem_list_page: most-recently-created first."""
    return poem.poem_created_at or datetime.min.replace(tzinfo=timezone.utc)


def render_poem_list_page(
    env: Environment, poems: list[Poem], today: date | None = None
) -> str:
    """Render the /poems/ list page."""
    today = today or date.today()
    ordered = sorted(poems, key=_poem_recency_sort_key, reverse=True)
    template = env.get_template("poems.html")
    return template.render(
        poems=ordered,
        new_poem_ids=find_recently_created_poem_ids(poems, today),
    )


def render_poem_detail_page(env: Environment, poem: Poem) -> str:
    """Render a single /poems/<slug>/ detail page."""
    parts = poem.poem_body_markdown.split("\n---\n", 1)
    poem_html = render_markdown_to_safe_html(parts[0])
    comments_html = (
        render_markdown_to_safe_html(parts[1]) if len(parts) > 1 else None
    )
    template = env.get_template("poem_detail.html")
    return template.render(
        poem=poem,
        poem_html=poem_html,
        comments_html=comments_html,
        has_math=bool(_MATH_DELIMITER_RE.search(poem.poem_body_markdown)),
    )


def render_about_page(
    env: Environment, heatmap_cells: list[tuple[date, int, int]]
) -> str:
    """Render the /about/ page."""
    template = env.get_template("about.html")
    return template.render(heatmap_cells=heatmap_cells)
