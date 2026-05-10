# Веб-сервис резервирования билетов

Курсовой проект по дисциплине «Бэкенд-разработка».

Приложение представляет собой backend-сервис для работы с билетами на киносеансы и театральные постановки. REST API позволяет получать список мероприятий и сеансов, просматривать билеты, создавать временное резервирование, выполнять `mock`-покупку, отменять бронь и отменять покупку.

## Стек технологий

- Python 3
- Django
- Django REST Framework
- drf-spectacular
- SQLite
- pytest

## Возможности проекта

- каталог мероприятий;
- получение сеансов по дате;
- получение сеансов выбранного мероприятия;
- просмотр билетов выбранного сеанса;
- резервирование билета на 1 минуту;
- автоматическое освобождение просроченной брони;
- `mock`-покупка билета;
- ручная отмена резервирования;
- отмена покупки с возвратом билета в доступное состояние;
- административная панель Django;
- Swagger UI и OpenAPI-схема;
- ручное тестирование через Postman;
- автоматизированное тестирование через `pytest`.

## Структура проекта

- `config/` — конфигурация Django-проекта;
- `reservations/` — основная логика приложения;
- `reservations/models.py` — модели данных;
- `reservations/views.py` — представления API;
- `reservations/serializers.py` — сериализаторы и валидация;
- `reservations/services.py` — сервисная логика;
- `reservations/admin.py` — настройки административной панели;
- `reservations/tests.py` — тесты;
- `pytest.ini` — конфигурация `pytest`;
- `.coveragerc` — конфигурация покрытия тестами.

## Установка и запуск

### 1. Клонирование репозитория

```bash
git clone https://github.com/KapRun17/Backend_Coursework.git
cd Backend_Coursework
```

### 2. Создание виртуального окружения

```bash
python -m venv .venv
```

### 3. Активация виртуального окружения

Linux / macOS:

```bash
source .venv/bin/activate
```

Windows:

```bash
.venv\Scripts\activate
```

### 4. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 5. Установка инструментов тестирования

```bash
pip install pytest pytest-django pytest-cov coverage
```

### 6. Применение миграций

```bash
python manage.py migrate
```

### 7. Заполнение базы демонстрационными данными

```bash
python manage.py seed_demo_data --reset
```

### 8. Запуск сервера

```bash
python manage.py runserver
```

После запуска будут доступны:

- Swagger UI: [http://127.0.0.1:8000/api/docs/](http://127.0.0.1:8000/api/docs/)
- OpenAPI schema: [http://127.0.0.1:8000/api/schema/](http://127.0.0.1:8000/api/schema/)
- Django Admin: [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/)

## Демонстрационные учетные записи

После выполнения команды `python manage.py seed_demo_data --reset` создаются:

Пользователь:

- `username`: `demo_user`
- `password`: `demo_pass_123`

Администратор:

- `username`: `demo_admin`
- `password`: `demo_admin_123`

## Основные команды

Проверка проекта:

```bash
python manage.py check
```

Запуск встроенных Django-тестов:

```bash
python manage.py test
```

Запуск `pytest`:

```bash
python -m pytest -q
```

Проверка покрытия:

```bash
python -m pytest -q --cov=reservations --cov=config --cov-report=term-missing
```

Генерация OpenAPI-схемы:

```bash
python manage.py spectacular --validate --file schema.yml
```

## Основные endpoint'ы API

### Справочные данные

- `GET /api/health/`
- `GET /api/events/`
- `GET /api/sessions/by-date/?date=YYYY-MM-DD`
- `GET /api/events/<event_id>/sessions/`
- `GET /api/sessions/<session_id>/tickets/`

### Резервирования

- `POST /api/reservations/`
- `GET /api/reservations/list/`
- `GET /api/reservations/<reservation_id>/`
- `POST /api/reservations/<reservation_id>/cancel/`
- `POST /api/reservations/<reservation_id>/purchase/`
- `POST /api/reservations/<reservation_id>/purchase/cancel/`

### Покупки

- `GET /api/purchases/`

## Примеры GET-запросов

Проверка доступности API:

```bash
curl http://127.0.0.1:8000/api/health/
```

Получение списка мероприятий:

```bash
curl http://127.0.0.1:8000/api/events/
```

Получение сеансов по дате:

```bash
curl "http://127.0.0.1:8000/api/sessions/by-date/?date=2026-05-10"
```

Получение сеансов мероприятия:

```bash
curl http://127.0.0.1:8000/api/events/1/sessions/
```

Получение билетов сеанса:

```bash
curl http://127.0.0.1:8000/api/sessions/1/tickets/
```

Получение списка резервирований пользователя:

```bash
curl "http://127.0.0.1:8000/api/reservations/list/?user_id=1"
```

Получение списка покупок пользователя:

```bash
curl "http://127.0.0.1:8000/api/purchases/?user_id=1"
```

## Примеры POST-запросов

### Создание резервирования

```bash
curl -X POST http://127.0.0.1:8000/api/reservations/ \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 1,
    "ticket_id": 2,
    "customer_name": "Иван Петров",
    "customer_email": "ivan@example.com",
    "comment": "Нужен билет у прохода"
  }'
```

### Mock-покупка билета

```bash
curl -X POST http://127.0.0.1:8000/api/reservations/3/purchase/ \
  -H "Content-Type: application/json" \
  -d '{}'
```

### Отмена резервирования

```bash
curl -X POST http://127.0.0.1:8000/api/reservations/3/cancel/ \
  -H "Content-Type: application/json" \
  -d '{}'
```

### Отмена покупки

```bash
curl -X POST http://127.0.0.1:8000/api/reservations/3/purchase/cancel/ \
  -H "Content-Type: application/json" \
  -d '{}'
```

## Как тестировать через Postman

1. Запустить сервер:

```bash
python manage.py runserver
```

2. Заполнить базу:

```bash
python manage.py seed_demo_data --reset
```

3. В Postman использовать базовый адрес:

```text
http://127.0.0.1:8000
```

4. Последовательно проверить:

- `GET /api/events/`
- `GET /api/events/1/sessions/`
- `GET /api/sessions/1/tickets/`
- `POST /api/reservations/`
- `POST /api/reservations/{reservation_id}/purchase/`
- `POST /api/reservations/{reservation_id}/cancel/`
- `POST /api/reservations/{reservation_id}/purchase/cancel/`

## Логика работы с билетом

1. Пользователь получает список мероприятий или сеансов.
2. Пользователь выбирает сеанс и место.
3. При создании резервирования билет получает статус `reserved`.
4. Бронь действует 1 минуту.
5. Если покупка не завершена вовремя, бронь истекает, а билет снова становится `available`.
6. При `mock`-покупке билет получает статус `sold`.
7. При отмене брони или отмене покупки билет возвращается в состояние `available`.

## Тестирование

В проекте используются:

- Swagger UI для ручной проверки API;
- Postman для ручного тестирования HTTP-запросов;
- `pytest` для автоматизированного тестирования;
- `pytest-cov` для проверки покрытия.

Основные команды:

```bash
python -m pytest -q
python -m pytest -q --cov=reservations --cov=config --cov-report=term-missing
```

Текущее состояние тестов:

- все тесты проходят успешно;
- покрытие кода тестами составляет `100%`.

## Примечания

- В проекте используется `mock`-покупка без подключения реального платежного шлюза.
- Освобождение просроченной брони выполняется при следующем обращении к API или административной панели.
- Проект может быть расширен добавлением полноценной аутентификации, реальной оплаты и отдельной клиентской части.
