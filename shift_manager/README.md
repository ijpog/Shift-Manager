# Shift Manager

## Описание

Shift Manager — веб-приложение для управления сменами и расписанием сотрудников.

## Возможности

- Управление сотрудниками с несколькими ролями и ставками
- Визуальный календарь с drag-and-drop
- Создание и перемещение смен
- Проекты и привязка смен к ним
- Одобрение задач администратором
- Отчёты с графиками (Chart.js)
- Роли: Руководитель (admin) и Сотрудник (employee)

## Установка

```bash
git clone https://github.com/ijpog/Shift-Manager.git
cd Shift-Manager/shift_manager/backend
pip install -r requirements.txt
python app.py
```

## Учётные записи

| Роль | Логин | Пароль |
|------|-------|--------|
| Руководитель | admin | admin123 |
| Сотрудник | employee | employee123 |

## Технологии

Python, Flask, SQLite, Chart.js, Vanilla JS
