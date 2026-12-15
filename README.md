# ⚡ Прогнозирование цен на aFRR capacity-рынке электроэнергии Day-Ahead

<div align="center">

![Status](https://img.shields.io/badge/status-in%20progress-yellow)
![Track](https://img.shields.io/badge/track-ML-orange)
![Level](https://img.shields.io/badge/level-base%2Fmiddle-red)
![Team](https://img.shields.io/badge/team-4%20members-purple)
![Python](https://img.shields.io/badge/Python-3.14-blue?logo=python&logoColor=white)

**Тема №121 · Трек: Machine Learning · Уровень: base / middle**

</div>

---

## 📌 О проекте

Прогнозирование цен на **aFRR capacity-рынке** электроэнергии **Day-Ahead** (Венгрия)
на следующие сутки по часовым данным. Точный прогноз помогает участникам рынка
принимать торговые решения и снижать финансовые риски.

В проекте сравниваются простые бейзлайны и ML-модели на исторических рыночных данных
и прогнозах внешних факторов. Финальная цель — **сервис на FastAPI**, который принимает
данные и возвращает прогноз цены.

---

## 🎯 Цель и задачи

**Цель:** разработка моделей прогнозирования цен на aFRR capacity-рынке Day-Ahead
на следующие сутки.

**Задачи:**

- [x] Подключение к PostgreSQL и загрузка данных
- [x] Разведочный анализ: сезонность, выбросы, взаимосвязи признаков
- [x] Построение признаков: календарь, лаги цены, экзогенные прогнозы
- [x] Бейзлайны, метрика и валидация по времени (чекпоинт 3)
- [x] Линейные модели и модели команды (Linear/Ridge/Lasso, KNN, CatBoost)
- [x] Сервис на FastAPI: инференс, JWT, история, статистика, Docker (чекпоинт 4)
- [ ] Нейронные сети и сравнение с ML (чекпоинт 6)
- [ ] MLflow и воспроизводимость экспериментов (чекпоинт 7)

---

## 📊 Данные

Источник — PostgreSQL 16, таблица `public.afrr_prices`.

| Параметр | Значение |
|---|---|
| Период | 2023-01-01 … 2025-12-31, часовой шаг |
| Строк | 26 304 |
| Целевая переменная | `target_vwap_up` — VWAP aFRR UP, €/МВт·ч |
| Признаки | `consumption`, `wind`, `solar`, `nuclear`, `temperature`, `exchange_net_export` |
| Пустая колонка | `carbon_intensity_production` — 100% NaN, удалена |

Важно: первые **2 470 часов** (2023-01-01 … 2023-04-13) — сплошной нулевой блок,
артефакт выгрузки. После его удаления доля нулевых цен ≈ 1.8%, а не 11%.
Остальные нули — реальные часы без активаций.

---

## 👥 Состав команды

| № | ФИО | Роль | GitHub |
|:-:|-----|------|--------|
| 1 | Крамсков Даниил Павлович | 🧭 Капитан | [@kramskovdaniil](https://github.com/kramskovdaniil) |
| 2 | Танташев Руслан Рафаильевич | 💻 ML-инженер | [@RusTantas](https://github.com/RusTantas) |
| 3 | Давыдов Николай Александрович | 💻 ML-инженер | [@KolyaDavydov](https://github.com/KolyaDavydov) |
| 4 | Бунтин Владислав Романович | 💻 ML-инженер | [@ver5us1](https://github.com/ver5us1) |

### 🎓 Руководители проекта

- **Сулейманов Нихат**
- **Александр Голубев**

---

## 🚀 Быстрый старт

Требования: **Python 3.14+**, [uv](https://docs.astral.sh/uv/), Jupyter, SSH-ключ для доступа к БД, Docker (для сервиса).

```bash
git clone https://github.com/ver5us1/team134-project.git
cd team134-project
uv sync
```

### 1. SSH-туннель к БД

PostgreSQL не доступен из интернета напрямую — только через туннель.
Добавьте в `~/.ssh/config` (адрес сервера и ключ — у капитана команды):

```
Host db134
    HostName <SERVER_IP>
    User dbgate
    IdentityFile ~/.ssh/id_ed25519
    LocalForward 5432 127.0.0.1:5432
    ExitOnForwardFailure yes
    ServerAliveInterval 30
```

Поднимите туннель в отдельном окне:

```bash
ssh -N db134
```

### 2. Переменные окружения

```bash
cp .env.example .env
```

Заполните `.env`:

```dotenv
DB_HOST=127.0.0.1
DB_PORT=5432
DB_NAME=team134_db
DB_USER=team_ro
DB_PASSWORD=<пароль у капитана>
```

### 3. Проверка подключения

```bash
uv run python -m src.data.test_connection
```

Ожидаемый результат: 26 304 строки, средняя цена ≈ 23.44 €/МВт·ч.

### 4. Jupyter

```bash
uv run jupyter lab
```

---

## 🗄 База данных

| Параметр | Значение |
|---|---|
| СУБД | PostgreSQL 16 |
| Доступ | только через SSH-туннель `db134` |
| Хост после туннеля | `127.0.0.1:5432` |
| База | `team134_db` |
| Пользователь | `team_ro` (только чтение) |
| Таблица | `public.afrr_prices` |

Ограничения на стороне сервера:

- **только чтение** — `INSERT/UPDATE/DELETE/CREATE` запрещены;
- не больше **5 одновременных соединений**;
- запрос дольше **60 секунд** прерывается;
- простаивающая транзакция закрывается через **120 секунд**.

Пароль хранится только в локальном `.env` (в `.gitignore`). В репозитории — только
`.env.example` с плейсхолдерами.

---


## 🌐 Сервис FastAPI

ML-сервис на FastAPI: принимает дату/час и экзогенные прогнозы, достаёт лаги цены из истории,
запускает модель `huber_v1` (**HuberRegressor**, MAE 4.518 на тесте 2025) и сохраняет предсказание.
Доступ к данным — через SQLAlchemy ORM, миграции — Alembic.

### Запуск

```bash
cp .env.example .env
# заполнить POSTGRES_PASSWORD, JWT_SECRET, ADMIN_PASSWORD, VIEWER_PASSWORD
docker compose up --build
```

- Swagger UI: <http://localhost:8000/docs>
- Сервис сам применяет миграции Alembic, создаёт пользователей `admin`/`viewer` и загружает
  снимок `afrr_prices` в локальный PostgreSQL.
- Контейнер запускается от непривилегированного `appuser`, есть `.dockerignore`.
- Локальный `docker compose` не требует SSH-туннеля: цены загружаются из `data/seed/afrr_prices.csv.gz`.
- Сброс локальной БД: `docker compose down -v`.
- Внешний режим (prod): задать `DATABASE_URL` для `team134_service`,
  `SOURCE_DATABASE_URL` для `team134_db`, `SEED_SOURCE_ON_START=false` и поднять SSH-туннель `db134`.

### Маршруты

| Метод | Маршрут | Доступ | Назначение |
|---|---|---|---|
| GET | `/info` | открыт | описание сервиса и модели |
| GET | `/health` | открыт | проверка сервиса и обеих БД |
| POST | `/auth/token` | открыт | выдача JWT (OAuth2 password flow) |
| POST | `/forward` | открыт | прогноз цены |
| GET | `/history` | открыт | история предсказаний, фильтры и пагинация |
| DELETE | `/history` | **JWT admin** | удалить историю; обычный пользователь получает `403` |
| GET | `/models` | открыт | версии моделей и метрики |
| GET | `/stats` | открыт | статистика вызовов и квантили времени ответа |

### Примеры

```bash
curl -s http://localhost:8000/info
curl -s http://localhost:8000/health

curl -s -X POST http://localhost:8000/forward \
  -H "Content-Type: application/json" \
  -d '{
    "timestamp": "2025-01-15T12:00:00Z",
    "consumption": 4800.0,
    "wind": 80.0,
    "solar": 250.0,
    "nuclear": 1900.0,
    "temperature": 3.2,
    "exchange_net_export": -1100.0
  }'
```

Для `DELETE /history` нужен токен администратора:

```bash
curl -s -X POST http://localhost:8000/auth/token \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin&password=<ADMIN_PASSWORD>"

curl -s -X DELETE http://localhost:8000/history \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

`timestamp` должен быть с часовым поясом и ровно на начале часа. Лаги 24 и 168 часов берутся из
`afrr_prices`; если для них нет истории, сервис возвращает `404`. При невалидном запросе — `422`.

### Тесты и качество кода

```bash
uv sync
uv run pytest
uv run ruff check src scripts tests alembic
uv run mypy src
```

Проверяются `/info`, `/health`, `422`, `401`/`403`, основной сценарий `/forward → /history`
и удаление истории администратором. Модель переобучается командой
`uv run python -m scripts.train_model`.

---

## 🧠 Метрика и валидация

- **MAE** — основная метрика (€/МВт·ч, устойчива к редким спайкам).
- **RMSE** и **WAPE** — вспомогательные.
- `WAPE = MAE / средняя цена` на одном и том же тесте.
- Валидация — только по времени: `TimeSeriesSplit` на train.
- Тест — 2025 год, один финальный прогон после выбора модели.

Бейзлайн для сравнения — цена неделю назад (`lag_168`). Пример результата минимальной
линейной модели на тесте 2025:

| Модель | MAE | RMSE | WAPE |
|---|---:|---:|---:|
| **HuberRegressor (сервис, `huber_v1`)** | **4.518** | **13.971** | **31.95%** |
| LinearRegression (7 экзогенных + календарь + лаги) | 8.029 | 15.275 | 56.78% |
| Бейзлайн `lag_168` | 8.768 | 23.118 | 62.00% |

Остальные модели и эксперименты — в ноутбуках команды.

### Сравнение работ команды

| Работа | Модель | Тест | MAE | Бейзлайн на том же тесте |
|---|---|---:|---:|---:|
| Руслан | LinearRegression (OLS, 13 признаков) | весь 2025 | 8.029 | 8.768 (`lag_168`) |
| Руслан | HuberRegressor (сервис, 13 признаков) | весь 2025 | 4.518 | 8.768 (`lag_168`) |
| Владислав | линейная регрессия с L1-лоссом | весь 2025 | 4.450 | 8.768 (`lag_168`) |
| Николай | CatBoost + Optuna | 2025 H2 | 2.534 | 2.603 (`lag_24`) |
| Николай | Lasso V3 | 2025 H2 | 5.500 | 2.603 (`lag_24`) |
| Даниил | HuberRegressor | весь 2025 | 4.472 | 4.839 (`lag_24`) |

> Цифры сравнимы только внутри одного тестового окна. У Николая тест — второе полугодие 2025
> (средняя цена 7.09 против 14.14 за весь год), поэтому его MAE ниже. На H2 медианная линейная
> регрессия на наших признаках даёт MAE 2.467 — то есть CatBoost обходит суточный бейзлайн
> совсем немного. У Владислава и Даниила тест — полный 2025, и оба используют
> робастный/MAE-лосс: 4.450 и 4.472 против `lag_24` 4.839 — это честное улучшение.

---

## 📓 Ноутбуки

| Ноутбук | Автор | Содержание |
|---|---|---|
| `EDA_group_134.ipynb` | Николай Давыдов | общий EDA: качество данных, сезонность, корреляции |
| `eda_daniil.ipynb` | Даниил Крамсков | EDA |
| `eda_davydov.ipynb` | Николай Давыдов | расширенный EDA |
| `eda_ruslan.ipynb` | Руслан Танташев | EDA |
| `eda_vladislav.ipynb` | Владислав Бунтин | EDA |
| `ML_nikolay_davydov.ipynb` | Николай Давыдов | бейзлайны, Linear/Ridge/Lasso, KNN, CatBoost, GridSearchCV, walk-forward |
| `daniil_checkpoint3.ipynb` | Даниил Крамсков | бейзлайны, LinearRegression, HuberRegressor, TimeSeriesSplit |
| `vladislav_models_2025_final.ipynb` | Владислав Бунтин | ML-модели, KNN |
| `Ruslan_checkpoint3.ipynb` | Руслан Танташев | минимальное решение чекпоинта 3: недельный бейзлайн + LinearRegression |

---

## 📂 Структура репозитория

```text
team134-project/
│
├── README.md
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
├── alembic.ini
├── description.md                  # дополнительная инструкция по окружению
├── pyproject.toml                  # зависимости (uv)
├── uv.lock
├── .env.example                    # шаблон переменных окружения
├── .gitignore
├── test_db.py
│
├── notebooks/                      # основные артефакты проекта
│   ├── EDA_group_134.ipynb
│   ├── eda_daniil.ipynb
│   ├── eda_davydov.ipynb
│   ├── eda_ruslan.ipynb
│   ├── eda_vladislav.ipynb
│   ├── daniil_checkpoint3.ipynb
│   ├── ML_nikolay_davydov.ipynb
│   ├── vladislav_models_2025_final.ipynb
│   └── Ruslan_checkpoint3.ipynb
│
├── src/                            # код сервиса
│   ├── api/                        # FastAPI: роуты, схемы, Depends, middleware
│   │   ├── app.py
│   │   ├── deps.py
│   │   ├── middleware.py
│   │   ├── schemas.py
│   │   └── routers/                # auth, forward, history, info, models, stats
│   ├── services/                   # бизнес-логика: prediction, history, stats, bootstrap
│   ├── db/                         # SQLAlchemy: base, models, session
│   ├── ml/                         # признаки и загрузка модели
│   ├── core/                       # настройки и JWT/пароли
│   └── data/                       # db.py и test_connection.py
│
├── alembic/                        # миграции схемы сервисной БД
├── artifacts/                      # huber_v1.joblib + huber_v1.json
├── scripts/                        # train_model.py, bootstrap.py, start.sh
├── tests/                          # pytest + TestClient
│   ├── conftest.py
│   └── test_api.py
│
├── data/                           # данные
│   ├── seed/afrr_prices.csv.gz     # снимок для локальной БД (в Git)
│   ├── raw/                        # исходный CSV (локально)
│   ├── processed/                  # parquet/CSV после обработки (локально)
│   └── external/                   # внешние данные (локально)
│
├── models/                         # локально: сохранённые модели
└── reports/figures/                # локально: графики
```

`notebooks/local/` — локальные черновики, в `.gitignore`.

---

## 🛠 Технологический стек

**Язык и окружение:** Python 3.14 · uv · Jupyter · Git · Docker

**Данные и ML:** NumPy · pandas · scikit-learn · statsmodels · Optuna · SHAP ·
CatBoost · XGBoost · LightGBM

**Backend:** FastAPI · Uvicorn · JWT · SQLAlchemy · Alembic

**База данных:** PostgreSQL 16 · psycopg · SQLAlchemy

**Визуализация:** Matplotlib · Seaborn

**Тесты и качество:** pytest · httpx · ruff · mypy

**В планах:** MLflow (чекпоинт 7) · нейронные сети (чекпоинт 6)

---

## 🗓 План работы

| Период | Этап | Статус |
|---|------|:---:|
| До 6 октября | Тема, план, репозиторий | ✅ |
| До 10 ноября | Данные и EDA | ✅ |
| До 27 ноября | Метрика, бейзлайны, первые ML-модели | ✅ |
| До 15 декабря | FastAPI-сервис | ✅ |
| 10–15 января | Промежуточная защита | ⏳ |
| До 15 марта | Улучшение моделей и признаков | ⏳ |
| До 5 мая | Нейронные сети | ⏳ |
| Май – июнь | MLflow, анализ ошибок | ⏳ |
| 13–20 июня | Итоговая защита | ⏳ |

<details>
<summary>📖 Подробное описание этапов</summary>

**Чекпоинт 1.** Фиксируем тему и план, создаём репозиторий, оформляем README.

**Чекпоинт 2.** Собираем данные, проводим EDA: сезонность, выбросы, корреляции.

**Чекпоинт 3.** Выбираем метрику, строим бейзлайн и первые ML-модели, подбираем
гиперпараметры, сравниваем результаты.

**Чекпоинт 4.** Реализуем FastAPI-сервис: принимает данные — возвращает прогноз.

**Промежуточная защита.** Итоги семестра и планы на второй.

**Чекпоинт 5.** Улучшаем модель: новые признаки, очистка и расширение данных.

**Чекпоинт 6.** Нейронные сети и сравнение с ML.

**Чекпоинт 7.** MLflow, воспроизводимость, анализ ошибок и устойчивости.

**Итоговая защита.** Результаты за год.

</details>

---

## 🔗 Полезные ссылки

- 🌐 [Репозиторий проекта](https://github.com/ver5us1/team134-project)
- 🗄 Доступ к БД — через SSH-туннель `db134` (см. раздел «Быстрый старт»)

---

<div align="center">

**Команда 134** · Тема №121 · Годовой проект

</div>
