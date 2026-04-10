# JWT Auth Service

---

## Содержание

- [Описание проекта](#1-описание-проекта)
- [Функциональность](#2-функциональность)
- [Работа с токенами](#3-работа-с-токенами)
- [Роли и контент](#4-работа-с-ролями-и-контентом)
- [Безопасность](#5-возможные-уязвимости-и-защита)
- [Запуск](#6-запуск-проекта)
- [Переменные окружения](#7-переменные-окружения)
- [Примеры запросов](#8-примеры-запросов)
- [Сценарий проверки](#9-сценарий-проверки)

---

## 1. Описание проекта

Сервис аутентификации и авторизации с использованием JWT и Redis.

Реализовано:
- access / refresh токены
- хранение refresh токенов в Redis (whitelist)
- blacklist для access токенов
- logout / logout_all
- ролевая модель доступа к эндпоинтам
- базовая защита от повторного использования refresh токенов

---

## 2. Функциональность

### Аутентификация
- `POST /auth/login` 
  - проверка email и пароля
  - выдача пары access + refresh токенов
  
### Обновление токенов
- `POST /auth/refresh` 
  - валидация refresh токена
  - проверка активности токена в Redis
  - инвалидирование использованного refresh токена
  - выдача новой пары токенов

### Завершение сессии
- `POST /auth/logout`
  - access токен добавляется в blacklist
  - отзыв конкретного refresh токена (если передан)


- `POST /auth/logout-all`
  - blacklist текущего access токена
  - отзыв всех refresh токенов пользователя

### Роли
- `USER`, `ADMIN`
-  передаются в JWT
-  проверка доступа через dependency

### Хранение токенов
- refresh токены — Redis (whitelist)
- access токены — stateless + blacklist

---

## 3. Работа с токенами

### Access токен
- короткоживущий
- при logout добавляется в Redis blacklist
- используется для доступа к защищенным эндпоинтам

### Refresh токен
- долгоживущий
- хранится в Redis
- используется для получения новой пары токенов

### Хранилища

- `refresh_token:<jti>` — активные refresh токены
- `user_refresh_tokens:<user_id>` — список токенов пользователя
- `blacklist:<jti>` — отозванные access токены

### Revoke
- `logout`:
  - refresh удаляется
  - access попадает в blacklist
  

- `logout_all`
  - blacklist access токена
  - удаление всех refresh токенов пользователя

### Reuse detection
- если refresh токен отсутствует в Redis:
  - считается скомпрометированным
  - вызывается `revoke_all_refresh_tokens`
  - выбрасывается ошибка

---

## 4. Работа с ролями и контентом

- роль пользователя хранится в JWT payload (`role`)
- проверка выполняется на уровне зависимостей (dependency)
- доступ ограничивается на уровне эндпоинтов

Примеры:
- `/content/common` — доступен авторизованным пользователям (USER, ADMIN)
- `/content/admin` — только для ADMIN
- `/content/me` — требует аутентификации

---

## 5. Возможные уязвимости и защита

### Утечка access токена
Риск:
- доступ до истечения срока

Защита:
- короткий TTL
- проверка blacklist при каждом запросе
- добавление в blacklist при logout

---

### Утечка refresh токена
Риск:
- получение новой пары токенов

Защита:
- хранение в Redis
- инвалидирование при refresh и logout
- reuse detection отзывает все токены пользователя

---

### Replay / reuse
Риск:
- повторное использование refresh токена

Защита:
- refresh токен удаляется при использовании
- повторный запрос с тем же токеном приводит к отзыву всех refresh токенов пользователя

---

## 6. Запуск проекта

```bash
    docker compose up --build
```

Доступ:
```
    http://localhost:8000
```

OpenAPI:
```
    http://localhost:8000/docs
```

---

### 7. Переменные окружения

```yaml
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=db
DB_PORT=5432
DB_NAME=auth_db

REDIS_HOST=redis
REDIS_PORT=6379

APP_HOST=0.0.0.0
APP_PORT=8000

JWT_SECRET_KEY=change-me
JWT_HASH_ALGORITHM=HS256

ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7
```

---

### 8. Примеры запросов

### Login
```bash
    curl -X POST http://localhost:8000/auth/login \
      -H "Content-Type: application/json" \
      -d '{
        "email": "admin@example.com",
        "password": "admin123"
      }'
```

Ответ:
```
    {
      "access_token": "<access_token>",
      "refresh_token": "<refresh_token>",
      "token_type": "bearer"
    }
```

### Доступ к защищенному эндпоинту
```bash
    curl http://localhost:8000/content/admin \
      -H "Authorization: Bearer <access_token>"
```

### Logout
```bash
    curl -X POST http://localhost:8000/auth/logout \
      -H "Authorization: Bearer <access_token>" \
      -H "Content-Type: application/json" \
      -d '{
        "refresh_token": "<refresh_token>"
      }'
```

### Logout all
```bash
    curl -X POST http://localhost:8000/auth/logout-all \
      -H "Authorization: Bearer <access_token>"
 ```

### Тестовые пользователи
```
admin@example.com / admin123
user@example.com / user123
```

---

### 9. Сценарий проверки
1. Выполнить login и получить access_token и refresh_token
2. Использовать access_token для запроса к /content/me
3. Для admin проверить доступ к /content/admin
4. Выполнить refresh и получить новую пару токенов
5. Повторно отправить старый refresh токен и убедиться, что запрос завершается ошибкой
6. Выполнить logout и убедиться, что access токен больше не проходит проверку
7. При необходимости проверить состояние ключей в Redis