import logging

import anyio
import pymorphy2

from analyzer import analyze_urls, load_charged_words

TEST_ARTICLES = [
    'https://inosmi.ru/20260402/tramp-277802095.html',
    'https://inosmi.ru/20260402/poteri-277805280.html',
    'https://inosmi.ru/20260402/kitay-277804352.html',
    'https://inosmi.ru/20260402/ukraina-277804945.html',
    'https://inosmi.ru/20260402/vsu-277802691.html',
]


async def main():
    logging.basicConfig(level=logging.INFO)
    logging.getLogger('pymorphy2').setLevel(logging.WARNING)
    morph = pymorphy2.MorphAnalyzer()
    charged_words = load_charged_words()

    analysis_results = await analyze_urls(TEST_ARTICLES, morph, charged_words)
    for article_stats in analysis_results:
        print(f'URL: {article_stats["url"]}')
        print(f'Статус: {article_stats["status"]}')
        print(f'Рейтинг: {article_stats["rating"]}')
        print(f'Слов в статье: {article_stats["words_count"]}')
        print()


if __name__ == '__main__':
    anyio.run(main)
