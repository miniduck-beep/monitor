# Uptime Nexus API - Quick Start Guide

## URL
API доступен через **Tailscale VPN** по адресу: **http://100.121.222.76:8090**

> 💡 **Важно**: Для доступа к API необходимо быть подключенным к Tailscale VPN сети

## Endpoints

### Аутентификация

#### Регистрация
```bash
curl -X POST http://100.121.222.76:8090/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"your@email.com","password":"yourpassword"}'
```

#### Вход
```bash
curl -X POST http://100.121.222.76:8090/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"your@email.com","password":"yourpassword"}'
```

Ответ:
```json
{
  "access_token": "eyJ...",
  "token_type": "bearer"
}
```

### Подписки

#### Получить доступные тарифы
```bash
curl http://100.121.222.76:8090/api/subscriptions/plans
```

#### Получить свою подписку
```bash
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://100.121.222.76:8090/api/subscriptions/my
```

### Мониторы

#### Создать монитор
```bash
curl -X POST http://91.122.226.191:8090/api/monitors \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name":"My Website",
    "type":"https",
    "target":"https://example.com",
    "interval":60,
    "locations":["default"]
  }'
```

Типы мониторов: `http`, `https`, `ping`, `port`

#### Получить список мониторов
```bash
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://91.122.226.191:8090/api/monitors
```

#### Получить конкретный монитор
```bash
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://91.122.226.191:8090/api/monitors/1
```

#### Удалить монитор
```bash
curl -X DELETE -H "Authorization: Bearer YOUR_TOKEN" \
  http://91.122.226.191:8090/api/monitors/1
```

#### Приостановить монитор
```bash
curl -X POST -H "Authorization: Bearer YOUR_TOKEN" \
  http://91.122.226.191:8090/api/monitors/1/pause
```

#### Возобновить монитор
```bash
curl -X POST -H "Authorization: Bearer YOUR_TOKEN" \
  http://91.122.226.191:8090/api/monitors/1/resume
```

## Тарифные планы

### Free (Бесплатно)
- 5 мониторов
- 1 локация
- Минимальный интервал: 60 секунд

### Standard ($5/месяц)
- 20 мониторов
- 1 локация на выбор
- Минимальный интервал: 30 секунд

### Pro ($20/месяц)
- 100 мониторов
- До 10 локаций одновременно
- Минимальный интервал: 10 секунд

## Примеры использования

### Полный цикл работы

```bash
# 1. Регистрация
curl -X POST http://100.121.222.76:8090/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"Test123!"}'

# 2. Вход и получение токена
TOKEN=$(curl -s -X POST http://100.121.222.76:8090/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"Test123!"}' \
  | python3 -c "import sys, json; print(json.load(sys.stdin)['access_token'])")

# 3. Проверить свою подписку
curl -H "Authorization: Bearer $TOKEN" \
  http://100.121.222.76:8090/api/subscriptions/my

# 4. Создать монитор
curl -X POST http://100.121.222.76:8090/api/monitors \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name":"Google",
    "type":"https",
    "target":"https://google.com",
    "interval":60,
    "locations":["default"]
  }'

# 5. Получить список всех мониторов
curl -H "Authorization: Bearer $TOKEN" \
  http://100.121.222.76:8090/api/monitors
```

## Интерактивная документация

Swagger UI доступен по адресу: http://100.121.222.76:8090/docs

## Требования для доступа

### Tailscale VPN
Для доступа к API необходимо быть подключенным к Tailscale VPN:

1. **Установите Tailscale**:
   - macOS/Linux: https://tailscale.com/download
   - Windows: https://tailscale.com/download/windows
   - Mobile: Доступно в App Store и Google Play

2. **Войдите в вашу Tailscale сеть**:
   ```bash
   tailscale login
   ```

3. **Проверьте подключение**:
   ```bash
   ping 100.121.222.76
   curl http://100.121.222.76:8090/health
   ```

### Устройства в сети:
- **dock2** (100.121.222.76) - Сервер с Uptime Nexus API
- **dock1** (100.110.253.23) - Второй сервер
- **mac-t** (100.106.78.77) - MacBook

## Ошибки

### 401 Unauthorized
Токен отсутствует или недействителен. Получите новый токен через `/api/auth/login`

### 400 Bad Request
- `Monitor limit reached` - Достигнут лимит мониторов для вашего тарифа
- `No active subscription` - У пользователя нет активной подписки

### 404 Not Found
Монитор с указанным ID не найден или не принадлежит вам

## Технологии

- **Backend**: FastAPI + Python 3.11
- **База данных**: PostgreSQL 15
- **Кэш**: Redis 7
- **Мониторинг**: Uptime Kuma (планируется интеграция)
- **Контейнеризация**: Docker + Docker Compose
