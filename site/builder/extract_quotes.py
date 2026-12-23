"""Extract ad-quote blocks from Markdown."""

import hashlib
import re

from dataclasses import dataclass

# Match fenced ad-quote blocks without crossing the closing fence.
AD_QUOTE_RE = re.compile(
    r"```ad-quote[ \t]*\n(.*?)```",
    re.DOTALL,
)


@dataclass
class ExtractedQuote:
    quote_text: str

    @staticmethod
    def quote_hash(text: str) -> str:
        """Return an 8-character SHA-1 prefix for the first 100 characters."""
        sample = text[: min(100, len(text))]
        return hashlib.sha1(sample.encode("utf-8")).hexdigest()[:8]

    @property
    def quote_slug(self) -> str:
        """Return a slug for a quote."""
        return f"quote-{self.quote_hash(self.quote_text)}"


def extract_ad_quotes(body: str) -> list[ExtractedQuote]:
    """Return the text content of every ```ad-quote block in body."""
    return [
        ExtractedQuote(quote_text=m.group(1).strip())
        for m in AD_QUOTE_RE.finditer(body)
    ]


def preserve_newlines_as_hard_breaks(text: str) -> str:
    """Convert single newlines to hard breaks while keeping paragraphs."""
    paragraphs = re.split(r"\n\s*\n+", text.strip())
    return "\n\n".join("  \n".join(p.splitlines()) for p in paragraphs)


def _prefix_blockquote_line(line: str) -> str:
    """Format a line as Markdown blockquote syntax."""
    return f"> {line}" if line else ">"


def re_match_to_blockquote(m: re.Match) -> str:
    """Convert a matched ad-quote fence to a Markdown blockquote."""
    text = preserve_newlines_as_hard_breaks(m.group(1))
    blockquote = "\n".join(
        _prefix_blockquote_line(line) for line in text.splitlines()
    )
    return f"\n\n{blockquote}\n\n<!-- ad-quote boundary -->\n\n"


def replace_ad_quotes_with_blockquotes(body: str) -> str:
    """Replace ```ad-quote blocks with Markdown blockquote syntax."""
    return AD_QUOTE_RE.sub(re_match_to_blockquote, body)
