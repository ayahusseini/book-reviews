/**
 * Random quote widget — fetches all quotes once from /quotes.json and
 * picks one at random, both on page load and on refresh-button click.
 *
 * Each entry in quotes.json is shaped:
 *   { quote_html: "<p>...</p>", book_title: "...", book_url: "/books/.../" }
 */

let cachedQuotes = null;

function updateQuoteWidgets(quoteHtml, source) {
    const desktopBody = document.getElementById('quote-content');
    const desktopSource = document.getElementById('quote-source');
    if (desktopBody) desktopBody.innerHTML = quoteHtml;
    if (desktopSource) {
        desktopSource.replaceChildren('— ', createBookLink(source.title, source.url));
    }

    const mobileBody = document.getElementById('quote-content-mobile');
    const mobileSource = document.getElementById('quote-source-mobile');
    if (mobileBody) mobileBody.innerHTML = quoteHtml;
    if (mobileSource) {
        mobileSource.replaceChildren('— ', createBookLink(source.title, source.url));
    }
}

function createBookLink(bookTitle, bookUrl) {
    const link = document.createElement('a');
    link.href = typeof bookUrl === 'string' && bookUrl.startsWith('/books/')
        ? bookUrl
        : '/books/';
    link.textContent = bookTitle;
    return link;
}

function pickRandomQuote(quotes) {
    if (!quotes.length) return null;
    return quotes[Math.floor(Math.random() * quotes.length)];
}

function showRandomQuote(quotes) {
    const quote = pickRandomQuote(quotes);
    if (!quote) return;
    updateQuoteWidgets(quote.quote_html, {
        title: quote.book_title,
        url: quote.book_url,
    });
}

function loadQuotes() {
    if (cachedQuotes) return Promise.resolve(cachedQuotes);
    return fetch('/quotes.json')
        .then(function (response) {
            if (!response.ok) throw new Error('Network response was not ok');
            return response.json();
        })
        .then(function (quotes) {
            cachedQuotes = quotes;
            return quotes;
        });
}

function refreshQuote() {
    loadQuotes()
        .then(showRandomQuote)
        .catch(function (err) {
            console.error('Failed to refresh quote:', err);
        });
}

document.addEventListener('DOMContentLoaded', function () {
    const desktopBtn = document.getElementById('refresh-quote');
    const mobileBtn = document.getElementById('refresh-quote-mobile');

    if (desktopBtn) desktopBtn.addEventListener('click', refreshQuote);
    if (mobileBtn) mobileBtn.addEventListener('click', refreshQuote);

    refreshQuote();
});
