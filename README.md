# Фильтр желтушных новостей

Сервис анализирует статьи и оценивает «желтушность» текста по словарю заряженных слов.

Поддерживаемый источник сейчас один: [ИНОСМИ.РУ](https://inosmi.ru/). Для других сайтов нужны отдельные адаптеры в каталоге `adapters/`.

# Как установить

Нужен Python 3.10+.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

# Как запустить анализатор в консоли

```bash
python main.py
```

# Как запустить сервер

```bash
python server.py
```

Пример запроса:

```bash
curl 'http://127.0.0.1:8080/?urls=http://example.com,https://inosmi.ru/politic/20190629/245379332.html'
```

# Как запустить тесты

```bash
python -m pytest adapters/inosmi_ru.py
python -m pytest text_tools.py
python -m pytest server.py
```

# Цели проекта

Код написан в учебных целях. Это урок из курса по веб-разработке — [Девман](https://dvmn.org).
