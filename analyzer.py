import logging
import time
from contextlib import contextmanager
from enum import Enum
from pathlib import Path

import aiohttp
import anyio
import async_timeout

from adapters import ArticleNotFound, SANITIZERS
from text_tools import calculate_jaundice_rate, split_by_words

FETCH_TIMEOUT = 5
ANALYSIS_TIMEOUT = 3


class ProcessingStatus(Enum):
    OK = 'OK'
    FETCH_ERROR = 'FETCH_ERROR'
    PARSING_ERROR = 'PARSING_ERROR'
    TIMEOUT = 'TIMEOUT'


async def fetch(session, url):
    async with session.get(url) as response:
        response.raise_for_status()
        return await response.text()


@contextmanager
def track_analysis_time():
    started_at = time.monotonic()
    try:
        yield
    finally:
        elapsed = time.monotonic() - started_at
        logging.info('Анализ закончен за %.2f сек', elapsed)


def load_charged_words():
    dict_dir = Path(__file__).parent / 'charged_dict'
    words = []
    for filename in ('negative_words.txt', 'positive_words.txt'):
        filepath = dict_dir / filename
        with filepath.open(encoding='utf-8') as file:
            words.extend(line.strip() for line in file if line.strip())
    return words


async def process_article(session, article_url, morph, charged_words, analysis_results):
    try:
        async with async_timeout.timeout(FETCH_TIMEOUT):
            html = await fetch(session, article_url)
    except TimeoutError:
        analysis_results.append(
            {
                'url': article_url,
                'status': ProcessingStatus.TIMEOUT.value,
                'rating': None,
                'words_count': None,
            }
        )
        return
    except aiohttp.ClientError:
        analysis_results.append(
            {
                'url': article_url,
                'status': ProcessingStatus.FETCH_ERROR.value,
                'rating': None,
                'words_count': None,
            }
        )
        return

    try:
        text = SANITIZERS['inosmi_ru'](html, plaintext=True)
    except ArticleNotFound:
        analysis_results.append(
            {
                'url': article_url,
                'status': ProcessingStatus.PARSING_ERROR.value,
                'rating': None,
                'words_count': None,
            }
        )
        return

    try:
        with track_analysis_time():
            async with async_timeout.timeout(ANALYSIS_TIMEOUT):
                article_words = await split_by_words(morph, text)
                rating = calculate_jaundice_rate(article_words, charged_words)
    except TimeoutError:
        analysis_results.append(
            {
                'url': article_url,
                'status': ProcessingStatus.TIMEOUT.value,
                'rating': None,
                'words_count': None,
            }
        )
        return

    analysis_results.append(
        {
            'url': article_url,
            'status': ProcessingStatus.OK.value,
            'rating': rating,
            'words_count': len(article_words),
        }
    )


async def analyze_urls(article_urls, morph, charged_words):
    analysis_results = []
    async with aiohttp.ClientSession() as session:
        async with anyio.create_task_group() as task_group:
            for article_url in article_urls:
                task_group.start_soon(
                    process_article,
                    session,
                    article_url,
                    morph,
                    charged_words,
                    analysis_results,
                )

    analysis_results_by_url = {article['url']: article for article in analysis_results}
    return [analysis_results_by_url[url] for url in article_urls]
