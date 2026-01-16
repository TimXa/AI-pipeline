# Zero-Touch AI Pipeline (Backend Implementation)

Профессиональная реализация конвейера автоматизации для обработки архитектурных 3D-рендеров. Система спроектирована как оркестратор, объединяющий PostgreSQL, Vision AI (Perplexity) и State Machine для самовосстановления (Retries).

## 🚀 Основные возможности

- **Vision Analysis:** Автоматическая классификация сцен с использованием Perplexity Vision API. Извлечение тегов, типов снимков и рекомендаций по движению в JSONB.
- **Self-Healing State Machine:** Интеллектуальная система повторных попыток. Если контроль качества (QC) не пройден, система анализирует причину, корректирует параметры генерации (structure_scale, cfg_scale) и запускает процесс заново.
- **Middle+ Engineering:** 
    - Использование `UUID` для всех идентификаторов.
    - Хранение сложных данных в `JSONB` с возможностью индексации.
    - Идемпотентность вебхуков (защита от дублей).
    - Четкое разделение на слои: API (FastAPI), Схема (SQLAlchemy), Бизнес-логика (Services).

## 🛠 Технологический стек

- **FastAPI** — высокопроизводительный веб-фреймворк.
- **PostgreSQL** — основное хранилище с поддержкой JSONB.
- **SQLAlchemy** — ORM для работы с БД.
- **Httpx** — асинхронный клиент для внешних AI API.
- **Docker & Docker Compose** — быстрая контейнеризация всей инфраструктуры.

## 📦 Структура проекта

- `app/`
  - `main.py`: Эндпоинты вебхуков и логика идемпотентности.
  - `services.py`: Реализация Vision API и машины состояний ретраев.
  - `models.py`: SQL-схемы, полностью соответствующие ТЗ.
  - `config.py`: Управление настройками через переменные окружения.
- `docker-compose.yml`: Определение сервисов (App + DB).
- `Dockerfile`: Сборка оптимизированного Python-образа.

## 🏁 Быстрый запуск

### С использованием Docker (Рекомендуется)
1. Убедитесь, что у вас установлен Docker Desktop и он запущен.
2. Скопируйте `.env.example` в `.env` (если еще не сделано) и укажите ваш `PERPLEXITY_API_KEY` (если есть).
3. В корне проекта выполните:
   ```bash
   docker-compose up --build
   ```
4. Сервис будет доступен по адресу: `http://localhost:8000`

### Локальный запуск (без Docker)
1. Установите Python 3.9+.
2. Установите зависимости: `pip install -r requirements.txt`
3. Настройте `DATABASE_URL` в `.env` (можно использовать SQLite для тестов: `sqlite:///./test.db`).
4. Запустите сервер: `uvicorn app.main:app --reload`

## 🧪 Тестирование (Swagger)
Документация доступна по адресу: `http://localhost:8000/docs`

1. **POST `/webhook/new-render`**:
   - Тело запроса:
     ```json
     {
       "event": "new_render_uploaded",
       "property_id": "magnolia_dubai_001",
       "image_url": "https://s3.amazonaws.com/renders/living_room_sunset.jpg"
     }
     ```
2. **POST `/webhook/qc-result`**:
   - Тело запроса для проверки ретраев:
     ```json
     {
       "job_id": "UUID_ИЗ_ПЕРВОГО_ШАГА",
       "render_id": "UUID_ИЗ_БАЗЫ",
       "qc_result": {
         "verdict": "FAIL",
         "reason": "Geometry distortion",
         "suggested_fix": "increase_structure_strength"
       }
     }
     ```

## 📂 Состав сдачи
Согласно ТЗ, подготовлены:
- `app/` — исходный код (Python/FastAPI).
- `queries.sql` — DDL запросы для создания таблиц.
- `docker-compose.yml` & `Dockerfile` — для развертывания.
- `README.md` — данное описание.
