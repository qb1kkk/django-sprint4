# Блогикум

Учебный проект четвёртого спринта. Python 3.12, Django 5.1.1, SQLite.
Приложение blog обслуживает профили, записи и обсуждения. В pages находятся информационные страницы и обработчики ошибок.

## Первый запуск на macOS или Linux

Из корневой папки репозитория выполните команды по порядку. Загрузка db.json нужна только один раз в новую базу, до создания собственных пользователей.

```bash
python3.12 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
python blogicum/manage.py migrate
python blogicum/manage.py loaddata db.json
python blogicum/manage.py createsuperuser
python blogicum/manage.py runserver 127.0.0.1:8000
```

Откройте http://127.0.0.1:8000/ и зарегистрируйте обычного пользователя. Администрирование доступно по адресу http://127.0.0.1:8000/admin/. Часовой пояс — Москва. Письма сохраняются в blogicum/sent_emails. Изображения пользователей хранятся в blogicum/media.

## Проверка

```bash
python blogicum/manage.py check
python blogicum/manage.py makemigrations --check --dry-run
python -m pytest
python blogicum/manage.py test blog
python -m flake8 blogicum
```

Настройки и данные предназначены для локальной демонстрации. Для проверки обработчика 404 запустите DJANGO_DEBUG=0 python blogicum/manage.py runserver --insecure на локальном компьютере. Верните обычный запуск для демонстрации загруженных файлов. Не используйте учебные настройки на публичном сервере.
