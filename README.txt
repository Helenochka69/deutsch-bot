# Deutsch Telegram Bot

## Что внутри
- `bot.py` — основной код
- `words.csv` — артикли
- `nouns.csv` — множественное число
- `verbs.csv` — 3 формы глаголов
- `conjugation.csv` — спряжение
- `requirements.txt` — зависимости

## Локальный запуск
1. В `bot.py` вставь токен вместо `PASTE_YOUR_TOKEN_HERE`
2. Установи зависимости:
   `pip install -r requirements.txt`
3. Запусти:
   `python bot.py`

## Для облака
Можно использовать любой Python-хостинг, где задаются environment variables.
Лучше задать `TOKEN` как переменную окружения, а в `bot.py` оставить значение по умолчанию нетронутым.
