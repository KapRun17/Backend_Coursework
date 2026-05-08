# Веб-сервис резервирования билетов

Курсовой проект по дисциплине «Бэкенд-разработка».

Приложение представляет собой серверную часть сервиса для работы с билетами на киносеансы и театральные постановки. API позволяет:

- получать список мероприятий;
- получать список сеансов по дате или по выбранному мероприятию;
- просматривать билеты выбранного сеанса;
- создавать временное резервирование билета;
- выполнять mock-покупку;
- отменять резервирование и отменять покупку;
- просматривать историю резервирований и покупок.

Проект реализован как backend-приложение на Django с REST API и документацией Swagger UI.

## Стек технологий

- Python 3
- Django
- Django REST Framework
- drf-spectacular
- SQLite

## Основные возможности

- каталог мероприятий;
- выбор сеансов по дате;
- выбор сеансов по мероприятию;
- просмотр билетов конкретного сеанса;
- резервирование билета на 1 минуту;
- автоматическое освобождение просроченной брони;
- mock-покупка билета;
- отмена резервирования;
- отмена покупки с возвратом билета в доступное состояние;
- административная панель Django;
- Swagger UI для проверки API;
- команда заполнения базы демонстрационными данными.

## Структура проекта

- `config/` — конфигурация Django-проекта;
- `reservations/` — основная логика приложения;
- `reservations/models.py` — модели данных;
- `reservations/views.py` — представления API;
- `reservations/serializers.py` — сериализаторы и валидация;
- `reservations/services.py` — сервисная бизнес-логика;
- `reservations/admin.py` — административная панель;
- `reservations/tests.py` — тесты API.

## Установка и запуск

### 1. Клонирование репозитория

```bash
git clone https://github.com/KapRun17/Backend_Coursework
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

### 5. Применение миграций

```bash
python manage.py migrate
```

### 6. Заполнение базы демонстрационными данными

```bash
python manage.py seed_demo_data --reset
```

### 7. Запуск сервера

```bash
python manage.py runserver
```

После запуска будут доступны:

- Swagger UI: [http://127.0.0.1:8000/api/docs/](http://127.0.0.1:8000/api/docs/)
- OpenAPI schema: [http://127.0.0.1:8000/api/schema/](http://127.0.0.1:8000/api/schema/)
- Django Admin: [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/)

## Демонстрационные учетные записи

После выполнения команды `seed_demo_data --reset` создаются:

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

Запуск тестов:

```bash
python manage.py test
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

## Логика работы с билетом

1. Пользователь получает список мероприятий или сеансов.
2. Пользователь выбирает сеанс и место.
3. При создании резервирования билет получает статус `reserved`.
4. Бронь действует 1 минуту.
5. Если покупка не завершена вовремя, бронь истекает, а билет снова становится `available`.
6. При mock-покупке билет получает статус `sold`.
7. При отмене резервирования или отмене покупки билет возвращается в состояние `available`.

## Тестирование

В проекте используются:

- встроенные тесты Django;
- Swagger UI для ручной проверки API.

Запуск тестов:

```bash
python manage.py test
```

## Примечания

- В проекте используется `mock`-покупка без подключения реального платежного шлюза.
- Автоматическое освобождение просроченной брони выполняется при следующем обращении к API или административной панели.
- Проект может быть расширен добавлением полноценной аутентификации, реальной оплаты и отдельной клиентской части.
