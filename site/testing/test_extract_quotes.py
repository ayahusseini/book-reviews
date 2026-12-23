"""Tests for site/content/extract_quotes.py."""

from builder.extract_quotes import (
    ExtractedQuote,
    extract_ad_quotes,
    preserve_newlines_as_hard_breaks,
    replace_ad_quotes_with_blockquotes,
)
from builder.markdown import render_markdown_to_safe_html


class TestExtractAdQuotes:
    def test_finds_single_quote(self):
        body = "Before.\n```ad-quote\nA passage.\n```\nAfter."
        quotes = extract_ad_quotes(body)
        assert len(quotes) == 1
        assert quotes[0].quote_text == "A passage."

    def test_finds_multiple_quotes(self):
        body = "```ad-quote\nFirst.\n```\nMiddle.\n```ad-quote\nSecond.\n```"
        quotes = extract_ad_quotes(body)
        assert len(quotes) == 2
        assert quotes[0].quote_text == "First."
        assert quotes[1].quote_text == "Second."

    def test_trailing_whitespace_after_marker(self):
        body = "```ad-quote \nA passage.\n```"
        quotes = extract_ad_quotes(body)
        assert len(quotes) == 1
        assert quotes[0].quote_text == "A passage."

    def test_no_quotes_returns_empty(self):
        assert extract_ad_quotes("Just plain text.") == []

    def test_multiline_quote_captured(self):
        body = "```ad-quote\nLine one.\nLine two.\n```"
        quotes = extract_ad_quotes(body)
        assert "Line one." in quotes[0].quote_text
        assert "Line two." in quotes[0].quote_text

    def test_quote_text_is_stripped(self):
        body = "```ad-quote\n\n  A padded passage.  \n\n```"
        quotes = extract_ad_quotes(body)
        assert quotes[0].quote_text == "A padded passage."


class TestReplaceAdQuotesWithBlockquotes:
    def test_replaces_block_with_blockquote_syntax(self):
        body = "```ad-quote\nA quote.\n```"
        result = replace_ad_quotes_with_blockquotes(body)
        assert "```ad-quote" not in result
        assert "> A quote." in result

    def test_multiline_quote_each_line_prefixed(self):
        body = "```ad-quote\nLine one.\nLine two.\n```"
        result = replace_ad_quotes_with_blockquotes(body)
        assert "> Line one." in result
        assert "> Line two." in result

    def test_consecutive_lines_get_markdown_hard_breaks(self):
        body = "```ad-quote\nLine one.\nLine two.\n```"
        result = replace_ad_quotes_with_blockquotes(body)
        assert "> Line one.  \n> Line two." in result

    def test_blank_line_becomes_blockquote_paragraph_break(self):
        body = "```ad-quote\nFirst para.\n\nSecond para.\n```"
        result = replace_ad_quotes_with_blockquotes(body)
        assert "> First para.\n>\n> Second para." in result

    def test_rendered_consecutive_lines_include_br(self):
        body = "```ad-quote\nLine one.\nLine two.\n```"
        html = render_markdown_to_safe_html(
            replace_ad_quotes_with_blockquotes(body)
        )
        assert "<br>" in html or "<br/>" in html or "<br />" in html
        assert html.count("<p>") == 1

    def test_rendered_blank_line_makes_separate_paragraphs(self):
        body = "```ad-quote\nFirst para.\n\nSecond para.\n```"
        html = render_markdown_to_safe_html(
            replace_ad_quotes_with_blockquotes(body)
        )
        assert html.count("<p>") == 2
        assert (
            "<br>" not in html and "<br/>" not in html and "<br />" not in html
        )

    def test_quote_blocks_are_separate_from_following_prose_and_quotes(self):
        body = (
            "```ad-quote\nFirst quote.\n```\n\n"
            "```ad-quote\nSecond quote.\n```\n"
            "Prose between quotes:\n"
            "```ad-quote\nThird quote.\n```"
        )
        html = render_markdown_to_safe_html(
            replace_ad_quotes_with_blockquotes(body)
        )

        assert html.count("<blockquote>") == 3
        assert "<p>Prose between quotes:</p>" in html

    def test_text_outside_blocks_preserved(self):
        body = "Before.\n```ad-quote\nExtractedQuote.\n```\nAfter."
        result = replace_ad_quotes_with_blockquotes(body)
        assert "Before." in result
        assert "After." in result

    def test_no_blocks_returns_body_unchanged(self):
        text = "No ad-quote blocks here."
        assert replace_ad_quotes_with_blockquotes(text) == text


class TestPreserveNewlinesAsHardBreaks:
    def test_single_newlines_become_hard_breaks(self):
        assert (
            preserve_newlines_as_hard_breaks("Line one.\nLine two.")
            == "Line one.  \nLine two."
        )

    def test_blank_lines_become_paragraph_breaks(self):
        assert (
            preserve_newlines_as_hard_breaks("First.\n\nSecond.")
            == "First.\n\nSecond."
        )

    def test_strips_outer_whitespace(self):
        assert preserve_newlines_as_hard_breaks("\n  Hello.  \n") == "Hello."


class TestQuoteSlug:
    def test_slug_has_quote_prefix(self):
        q = ExtractedQuote(quote_text="Some text.")
        assert q.quote_slug.startswith("quote-")

    def test_slug_is_deterministic(self):
        q1 = ExtractedQuote(quote_text="Same text.")
        q2 = ExtractedQuote(quote_text="Same text.")
        assert q1.quote_slug == q2.quote_slug

    def test_different_text_different_slug(self):
        assert (
            ExtractedQuote(quote_text="Text A.").quote_slug
            != ExtractedQuote(quote_text="Text B.").quote_slug
        )

    def test_slug_uses_only_first_100_chars(self):
        short_text = "A" * 50
        long_text = "A" * 50 + "B" * 200
        # Both start the same 50 chars, but long_text goes beyond 100 chars
        # with unique content after 100 — same first 100 → same slug
        same_prefix = "A" * 100
        different_suffix_1 = same_prefix + "X"
        different_suffix_2 = same_prefix + "Y"
        assert (
            ExtractedQuote(quote_text=different_suffix_1).quote_slug
            == ExtractedQuote(quote_text=different_suffix_2).quote_slug
        )
