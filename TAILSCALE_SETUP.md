# Настройка доступа к Uptime Nexus через Tailscale

## 🔒 Безопасный доступ через VPN

Uptime Nexus развернут в приватной Tailscale VPN сети для максимальной безопасности.

## Tailscale сеть

### Сервер с API:
- **Hostname**: dock2
- **IP**: 100.121.222.76
- **API URL**: http://100.121.222.76:8090
- **Docs**: http://100.121.222.76:8090/docs

### Другие устройства в сети:
- **dock1**: 100.110.253.23
- **mac-t**: 100.106.78.77 (MacBook)
- **023**: 100.117.234.27 (Windows, offline)

## Быстрый старт

### 1. Установите Tailscale

#### macOS
```bash
brew install tailscale
# или скачайте с https://tailscale.com/download/mac
```

#### Linux (Ubuntu/Debian)
```bash
curl -fsSL https://tailscale.com/install.sh | sh
```

#### Windows
Скачайте установщик: https://tailscale.com/download/windows

#### iOS/Android
Установите из App Store или Google Play

### 2. Войдите в Tailscale
```bash
sudo tailscale up
```

Откроется браузер для авторизации. Используйте тот же аккаунт, что и администратор.

### 3. Проверьте подключение
```bash
# Проверьте свой IP в сети
tailscale ip -4

# Проверьте доступность сервера
ping 100.121.222.76

# Проверьте API
curl http://100.121.222.76:8090/health
```

Ожидаемый ответ:
```json
{"status":"healthy"}
```

## Примеры использования

### Регистрация через Tailscale
```bash
curl -X POST http://100.121.222.76:8090/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"your@email.com","password":"yourpassword"}'
```

### Вход
```bash
TOKEN=$(curl -s -X POST http://100.121.222.76:8090/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"your@email.com","password":"yourpassword"}' \
  | python3 -c "import sys, json; print(json.load(sys.stdin)['access_token'])")

echo $TOKEN
```

### Создание монитора
```bash
curl -X POST http://100.121.222.76:8090/api/monitors \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name":"My Site",
    "type":"https",
    "target":"https://example.com",
    "interval":60,
    "locations":["default"]
  }'
```

## Доступ с мобильных устройств

1. Установите Tailscale app на iOS/Android
2. Войдите в тот же аккаунт
3. Используйте URL: `http://100.121.222.76:8090`

## Преимущества Tailscale

✅ **Безопасность**
- End-to-end шифрование
- Нет открытых портов в интернет
- Контроль доступа на уровне пользователей

✅ **Простота**
- Автоматическая настройка
- Работает за NAT
- Не требует настройки роутера

✅ **Производительность**
- Прямое P2P соединение
- Минимальная задержка
- Работает через DERP relay при необходимости

## Управление доступом

### Добавить нового пользователя
1. Перейдите на https://login.tailscale.com/admin/machines
2. Нажмите "Share..."
3. Отправьте приглашение по email

### Проверить статус устройств
```bash
tailscale status
```

### Отключиться
```bash
tailscale down
```

## Troubleshooting

### Не могу подключиться к API
1. Проверьте, что Tailscale запущен:
   ```bash
   tailscale status
   ```

2. Проверьте доступность сервера:
   ```bash
   ping 100.121.222.76
   ```

3. Проверьте, что API работает:
   ```bash
   curl http://100.121.222.76:8090/health
   ```

### Tailscale не подключается
1. Перезапустите Tailscale:
   ```bash
   sudo tailscale down
   sudo tailscale up
   ```

2. Проверьте логи:
   ```bash
   sudo tailscale status --json
   ```

### API возвращает ошибки
1. Проверьте логи на сервере:
   ```bash
   ssh root@91.122.226.191 -p 322 "docker logs uptime-nexus-backend --tail 50"
   ```

2. Проверьте статус контейнеров:
   ```bash
   ssh root@91.122.226.191 -p 322 "docker ps | grep uptime-nexus"
   ```

## Контакты

- **Документация API**: http://100.121.222.76:8090/docs
- **API Guide**: См. API_GUIDE.md
- **Deployment Summary**: См. DEPLOYMENT_SUMMARY.md
