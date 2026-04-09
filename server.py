import asyncio
import logging
from functools import partial

import aiohttp
import pymorphy2
from aiohttp import web

import analyzer

MAX_URLS_PER_REQUEST = 10


async def analyze_articles_handler(request, morph, charged_words):
    raw_urls_param = request.query.get('urls', '')
    article_urls = [url.strip() for url in raw_urls_param.split(',') if url.strip()]
    if len(article_urls) > MAX_URLS_PER_REQUEST:
        return web.json_response(
            {'error': 'too many urls in request, should be 10 or less'},
            status=400,
        )

    analysis_results = await analyzer.analyze_urls(article_urls, morph, charged_words)
    payload = [
        {
            'status': article_stats['status'],
            'url': article_stats['url'],
            'score': article_stats['rating'],
            'words_count': article_stats['words_count'],
        }
        for article_stats in analysis_results
    ]
    return web.json_response(payload)


def main():
    logging.basicConfig(level=logging.INFO)
    logging.getLogger('pymorphy2').setLevel(logging.WARNING)
    morph = pymorphy2.MorphAnalyzer()
    charged_words = analyzer.load_charged_words()

    app = web.Application()
    app.router.add_get('/', partial(analyze_articles_handler, morph=morph, charged_words=charged_words))
    web.run_app(app, host='127.0.0.1', port=8080)


if __name__ == '__main__':
    main()


def test_process_article(monkeypatch):
    async def run_test_cases():
        analysis_results = []

        async def fetch_with_error(session, url):
            raise aiohttp.ClientError()

        monkeypatch.setattr(analyzer, 'fetch', fetch_with_error)
        await analyzer.process_article(None, 'http://fetch-error', None, [], analysis_results)
        assert analysis_results[-1] == {
            'url': 'http://fetch-error',
            'status': analyzer.ProcessingStatus.FETCH_ERROR.value,
            'rating': None,
            'words_count': None,
        }

        async def fetch_ok(session, url):
            return '<html></html>'

        def sanitizer_raises_article_not_found(html, plaintext=False):
            raise analyzer.ArticleNotFound()

        monkeypatch.setattr(analyzer, 'fetch', fetch_ok)
        monkeypatch.setitem(analyzer.SANITIZERS, 'inosmi_ru', sanitizer_raises_article_not_found)
        await analyzer.process_article(None, 'http://parsing-error', None, [], analysis_results)
        assert analysis_results[-1] == {
            'url': 'http://parsing-error',
            'status': analyzer.ProcessingStatus.PARSING_ERROR.value,
            'rating': None,
            'words_count': None,
        }

        async def fetch_timeout(session, url):
            raise TimeoutError()

        monkeypatch.setattr(analyzer, 'fetch', fetch_timeout)
        await analyzer.process_article(None, 'http://timeout', None, [], analysis_results)
        assert analysis_results[-1] == {
            'url': 'http://timeout',
            'status': analyzer.ProcessingStatus.TIMEOUT.value,
            'rating': None,
            'words_count': None,
        }

    asyncio.run(run_test_cases())
