# gitflic-updater

Инструмент автоматического обновления [GitFlic](https://gitflic.ru) — self-hosted платформы для Git-репозиториев. Скрипт проверяет актуальную версию на сайте, скачивает релиз, собирает Docker-образ и перезапускает контейнер.

---

## Как это работает

```
main.py
   │
   ├── Проверить текущую версию (gitflic_version.json)
   ├── Получить актуальную версию (парсинг gitflic.ru)
   │
   ├── [версии совпадают] → выход, обновление не нужно
   │
   └── [новая версия доступна]
          ├── Скачать ZIP-архив релиза
          ├── Распаковать и сгенерировать Dockerfile
          ├── Собрать Docker-образ (openjdk:23-slim + gitflic.jar)
          ├── Сохранить новую версию в gitflic_version.json
          └── Запустить контейнер через docker-compose
```

---

## Стек

- **Python 3.11**
- **requests + BeautifulSoup4** — парсинг страницы релизов GitFlic
- **pydantic** — валидация версионного файла
- **PyYAML** — генерация `docker-compose.yml`
- **Docker** — сборка и запуск образа с GitFlic
- **python-decouple / python-dotenv** — конфигурация через `.env`
- **GitLab CI** — автоматический запуск обновления по расписанию

---

## Структура проекта

```
gitflic-updater/
├── UpdateGitflic.py      # Основной класс Gitflic — вся логика обновления
├── main.py               # Точка входа
├── models.py             # Pydantic-модель для gitflic_version.json
├── config.py             # Конфигурация из переменных окружения
├── libs/
│   └── logger_config.py  # Цветной логгер с уровнями DEBUG/INFO/ERROR
├── gitflic_version.json  # Хранит текущую установленную версию
├── .gitlab-ci.yml        # CI/CD: запуск обновления + деплой образа в Harbor
├── .env.example          # Пример переменных окружения
└── requirements.txt
```

---

## Быстрый старт

### 1. Клонировать репозиторий

```bash
git clone https://github.com/jakeerror/gitflic-updater.git
cd gitflic-updater
```

### 2. Установить зависимости

```bash
pip3 install -r requirements.txt
```

### 3. Создать файл `.env`

```bash
cp .env.example .env
```

Открыть `.env` и заполнить:

```env
GITFLIC_TOKEN=your_token_here
DEBUG=false
SLEEP_TIME=1
GITFLIC_FILE=gitflic_version.json
```

### 4. Запустить

```bash
python3 main.py
```

---

## Получение токена GitFlic

1. Войдите на [gitflic.ru](https://gitflic.ru)
2. Перейдите в **Профиль → Настройки → Транспортные токены**
3. Нажмите **«Создать»**, укажите название, поставьте галочку **«Чтение из реестра»**
4. Нажмите **«Создать токен»** и сохраните значение

> Токен отображается только один раз. Сохраните его сразу.

---

## Переменные окружения

| Переменная | Описание | По умолчанию |
| --- | --- | --- |
| `GITFLIC_TOKEN` | Токен для доступа к API GitFlic | — |
| `DEBUG` | Включить отладочные логи | `false` |
| `SLEEP_TIME` | Пауза между операциями (сек) | `1` |
| `GITFLIC_FILE` | Путь к файлу с текущей версией | `gitflic_version.json` |

---

## CI/CD

Файл `.gitlab-ci.yml` описывает два этапа:

**UpdateGitflic** — запускает `main.py`, который проверяет и применяет обновление.

**deployment** — собирает Docker-образ и пушит его в Harbor-реестр. Требует переменных в настройках GitLab CI:

| Переменная | Описание |
| --- | --- |
| `HARBOR_HOST` | Адрес Harbor-реестра |
| `HARBOR_PROJECT` | Название проекта в Harbor |
| `HARBOR_ROBOT` | Имя robot-аккаунта |
| `HARBOR_ROBOT_TOKEN` | Токен robot-аккаунта |

---

## Volumes GitFlic-контейнера

Docker-контейнер монтирует следующие директории с хоста:

```
./gitflic/data/repo      → /var/tmp/gitflic/repo
./gitflic/data/img       → /var/tmp/gitflic/img
./gitflic/data/releases  → /var/tmp/gitflic/releases
./gitflic/data/cicd      → /var/tmp/gitflic/cicd
./gitflic/data/log       → /var/tmp/gitflic/log
./gitflic/config/application.properties → /opt/gitflic/config/application.properties
```

Создайте эти директории перед первым запуском:

```bash
mkdir -p ./gitflic/data/{repo,img,releases,cicd,log} ./gitflic/config
```

---

## Требования к хосту

- Python 3.11+
- Docker и docker-compose
- Доступ к [gitflic.ru](https://gitflic.ru) для скачивания релизов
