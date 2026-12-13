# Система контроля дебиторской задолженности

## Используемые технологии

- Python 3.12
- FastAPI
- PyQt6
- PostgreSQL
- SQLAlchemy и Alembic
- Pandas и Scikit-learn
- Openpyxl

## Установка и запуск

1. Склонировать репозиторий:

```powershell
git clone <ссылка-на-репозиторий>
cd debt_control
```

2. Создать и активировать виртуальное окружение:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

3. Установить зависимости:

```powershell
pip install -r requirements.txt
```

4. Установить PostgreSQL 19 и создать базу данных:

```powershell
& "C:\Program Files\PostgreSQL\19\bin\psql.exe" -U postgres -c "CREATE DATABASE debt_control;"
```

5. Создать в корневой папке файл `.env` и указать параметры подключения:

```env
DATABASE_URL=postgresql+psycopg2://postgres:YOUR_PASSWORD@localhost:5432/debt_control
API_HOST=127.0.0.1
API_PORT=8000
```

Вместо `YOUR_PASSWORD` указать пароль PostgreSQL.

6. Создать таблицы и загрузить тестовые данные:

```powershell
alembic upgrade head
$env:PGCLIENTENCODING="UTF8"
& "C:\Program Files\PostgreSQL\19\bin\psql.exe" -U postgres -d debt_control -v ON_ERROR_STOP=1 -f dataset.sql
```

7. Запустить сервер:

```powershell
uvicorn backend.app.main:app --reload
```

8. Запустить приложение:

```powershell
python desktop/main.py
```

## Запуск PostgreSQL через Docker

В качестве альтернативы можно использовать Docker Desktop. Для этого необходимо указать `POSTGRES_PASSWORD` в файле `.env` и выполнить:

```powershell
docker compose up -d
```

После запуска контейнера настроить `DATABASE_URL` для подключения к Docker PostgreSQL и выполнить миграции и загрузку тестовых данных.

## Структура проекта

- `backend` — серверная часть приложения.
- `desktop` — графический интерфейс.
- `dataset.sql` — файл с тестовыми данными.
- `docker-compose.yml` — настройки Docker.
- `requirements.txt` — список зависимостей.