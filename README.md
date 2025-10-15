# Uptime Nexus - SaaS Platform for Uptime Monitoring

Облачная SaaS-платформа для мониторинга доступности веб-ресурсов на базе Uptime Kuma.

## Архитектура

- **Backend**: FastAPI + Python 3.11
- **Database**: PostgreSQL 15
- **Cache**: Redis 7
- **Monitoring**: Uptime Kuma (Socket.IO API)

## Возможности MVP (Фаза 1)

- ✅ Регистрация и аутентификация пользователей
- ✅ Три тарифных плана (Free, Standard, Pro)
- ✅ CRUD операции для мониторов
- ✅ Интеграция с Uptime Kuma API
- ✅ Личный кабинет пользователя
- ✅ Проверка лимитов по тарифному плану

## Тарифные планы

### Free
- 5 мониторов
- 1 локация
- Минимальный интервал проверки: 60 секунд

### Standard
- 20 мониторов
- 1 локация (на выбор)
- Минимальный интервал проверки: 30 секунд
- Цена: $5/месяц (USDT TRC-20)

### Pro
- 100 мониторов
- Несколько локаций одновременно
- Минимальный интервал проверки: 10 секунд
- Цена: $20/месяц (USDT TRC-20)

## Быстрый старт

### Локальная разработка

1. Клонируйте репозиторий
2. Создайте `.env` файл из `.env.example`
3. Запустите:

```bash
docker-compose up -d
```

API будет доступен на `http://localhost:8000`

### API Endpoints

#### Аутентификация
- `POST /api/auth/register` - Регистрация
- `POST /api/auth/login` - Вход
- `GET /api/auth/me` - Текущий пользователь

#### Мониторы
- `POST /api/monitors` - Создать монитор
- `GET /api/monitors` - Список мониторов
- `GET /api/monitors/{id}` - Получить монитор
- `DELETE /api/monitors/{id}` - Удалить монитор
- `POST /api/monitors/{id}/pause` - Приостановить
- `POST /api/monitors/{id}/resume` - Возобновить

#### Подписки
- `GET /api/subscriptions/plans` - Список тарифов
- `GET /api/subscriptions/my` - Моя подписка

## Развертывание на сервере

1. Скопируйте проект на сервер
2. Настройте `.env` файл
3. Запустите: `docker-compose up -d`
4. Backend будет доступен на порту 8000

## Интеграция с Uptime Kuma

Для подключения к существующему экземпляру Uptime Kuma укажите в `.env`:

```env
UPTIME_KUMA_URL=http://91.122.226.191:3001
UPTIME_KUMA_USERNAME=admin
UPTIME_KUMA_PASSWORD=your-password
```

## TODO (Следующие фазы)

- [ ] Интеграция с Cryptomus для приема платежей
- [ ] Webhook для автоматического обновления подписок
- [ ] Автоматический даунгрейд при истечении подписки
- [ ] Email уведомления
- [ ] Admin панель для управления воркерами
- [ ] Frontend на Vue.js/React
- [ ] Telegram уведомления

## Структура проекта

```
uptime-nexus/
├── backend/
│   ├── app/
│   │   ├── api/          # API endpoints
│   │   ├── models/       # SQLAlchemy models
│   │   ├── schemas/      # Pydantic schemas
│   │   ├── services/     # Business logic
│   │   ├── integrations/ # External integrations
│   │   ├── config.py
│   │   ├── database.py
│   │   └── main.py
│   ├── requirements.txt
│   └── Dockerfile
├── docker-compose.yml
└── .env
```

## Лицензия

MIT
