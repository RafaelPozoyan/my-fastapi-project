# my-fastapi-project

Домашнее задание по FastAPI: два микросервиса — список задач (ToDo) и сокращение ссылок (Short URL).
Оба хранят данные в SQLite, для каждого написан Dockerfile.

Что где лежит:

    todo_app/       ToDo-сервис: main.py, requirements.txt, Dockerfile
    shorturl_app/   сервис коротких ссылок: main.py, requirements.txt, Dockerfile
    docs/           отчёт по заданию (docx)

## Запуск локально

Нужен Python 3.11+. Из корня проекта:

    python -m venv .venv
    .venv\Scripts\activate
    pip install -r todo_app/requirements.txt
    pip install -r shorturl_app/requirements.txt

Дальше два терминала (venv активировать в обоих):

    # первый
    cd todo_app
    uvicorn main:app --port 8000

    # второй
    cd shorturl_app
    uvicorn main:app --port 8001

Swagger будет на http://localhost:8000/docs и http://localhost:8001/docs.

При локальном запуске базы создаются рядом с main.py: todo_app/todo.db и shorturl_app/shorturl.db.
Таблицы создаются при старте, если их ещё нет.

## Docker

Готовые образы с Docker Hub:

- `rafaelpozoian/todo-service:latest` — https://hub.docker.com/r/rafaelpozoian/todo-service
- `rafaelpozoian/shorturl-service:latest` — https://hub.docker.com/r/rafaelpozoian/shorturl-service

Запуск:

    docker volume create todo_data
    docker volume create shorturl_data

    docker run -d --name todo-service -p 8000:80 -v todo_data:/app/data rafaelpozoian/todo-service:latest
    docker run -d --name shorturl-service -p 8001:80 -v shorturl_data:/app/data rafaelpozoian/shorturl-service:latest

Пересобрать самому:

    docker build -t rafaelpozoian/todo-service:latest todo_app/
    docker build -t rafaelpozoian/shorturl-service:latest shorturl_app/

Внутри контейнера база лежит в `/app/data/todo.db` или `/app/data/shorturl.db`. Папка `/app/data` подключена именованным томом, поэтому данные переживают `docker restart` и пересоздание контейнера.

## Примеры curl

ToDo (порт 8000):

    curl -X POST http://localhost:8000/items -H "Content-Type: application/json" -d '{"title": "Сдать домашку", "description": "FastAPI"}'
    curl http://localhost:8000/items
    curl http://localhost:8000/items/1
    curl -X PUT http://localhost:8000/items/1 -H "Content-Type: application/json" -d '{"completed": true}'
    curl -X DELETE http://localhost:8000/items/1

Short URL (порт 8001):

    curl -X POST http://localhost:8001/shorten -H "Content-Type: application/json" -d '{"url": "https://example.com/very/long/path"}'
    curl -i http://localhost:8001/<short_id>
    curl http://localhost:8001/stats/<short_id>

В PowerShell вместо `curl` пишите `curl.exe`, а `<short_id>` заменяйте на id из ответа `/shorten`.

Проверка, что данные остались после перезапуска:

    docker restart todo-service shorturl-service
    curl http://localhost:8000/items
    curl http://localhost:8001/stats/<short_id>
