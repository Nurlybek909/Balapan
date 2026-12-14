# Balapan

FastAPI + SQLite оқу жобасы. Тәрбиеші балалардың күнделікті қатысуын белгілейді, ал директор таңдалған күн бойынша топтық есепті қарайды.

## Іске қосу

python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload

Сайт: http://127.0.0.1:8000
API: http://127.0.0.1:8000/docs

Демонстрацияда үлгілік балалар қолданылады.
