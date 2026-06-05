# 🎓 HomeTaskCreater

*LMS для IT-академии: задания с авто-проверкой кода, экзамены с таймером и единая панель преподавателя.*

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-6-092E20?logo=django&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-DB-003B57?logo=sqlite&logoColor=white)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5-7952B3?logo=bootstrap&logoColor=white)

---

## ✨ Возможности

- **Роли пользователей** — преподаватель и студент (`user.is_teacher()` / `user.is_student()`), кастомная модель `Accounts.UserModel` (`AbstractUser` + `role` + `avatar`).
- **Группы** — учебные группы с ресурсами (`GroupResource`) и объявлениями (`GroupAnnouncement`), управление составом студентов.
- **Задания** — выдача заданий с тест-кейсами, приём решений и комментирование сдач.
- **Авто-проверка Python-кода** — решение запускается в `subprocess` во временном файле с таймаутом; оценка = (пройденных тестов / всех тестов) × макс. балл (для заданий с `auto_grade=True` и `subject='python'`).
- **Несколько попыток** — у сдач и экзаменов нет `unique_together`, ведётся `attempt_number`.
- **Экзамены** — тесты с выбором ответа и ограничением по времени; таймер на клиенте (`localStorage`) с авто-сдачей, серверная валидация времени.
- **Уведомления** — колокольчик в навбаре, бейдж непрочитанных через context-processor, fetch-обновление списка.
- **Дашборд** — статистика, поиск и экспорт статистики групп в Excel (`openpyxl`, только для преподавателя).

## 🛠 Стек

- **Backend:** Python, Django 6.0
- **БД:** SQLite
- **Frontend:** Bootstrap 5 (CDN) + vanilla JS, шаблоны Django
- **Библиотеки:** Pillow (аватары), openpyxl (экспорт в Excel)
- **Авто-проверка:** `subprocess` + `tempfile` (стандартная библиотека)

## 🚀 Установка и запуск

```powershell
# Создание и активация виртуального окружения (папка venv!)
python -m venv venv ; .\venv\Scripts\Activate.ps1

# Зависимости
pip install -r requirements.txt

# Миграции
python manage.py migrate

# Создание суперпользователя (по желанию)
python manage.py createsuperuser

# Запуск сервера разработки
python manage.py runserver
```

Приложение будет доступно по адресу http://127.0.0.1:8000, админка — http://127.0.0.1:8000/admin/.

**Тестовый суперпользователь:** `admin` / `admin123` (роль — преподаватель).

## 🧩 Приложения

| Приложение | Роль | Ключевые модели |
|------------|------|-----------------|
| `Accounts` | Аутентификация и профиль | `UserModel` |
| `Groups` | Группы, ресурсы, объявления | `Group`, `GroupAnnouncement`, `GroupResource` |
| `Tasks` | Задания и авто-проверка | `Task`, `TestCase`, `Submission`, `SubmissionComment` |
| `Exams` | Экзамены с таймером | `Exam`, `Question`, `AnswerChoice`, `ExamResult`, `StudentAnswer` |
| `Dashboard` | Статистика, экспорт в Excel, поиск | — (без моделей) |
| `Notifications` | Уведомления-колокольчик | `Notification` |

Корневой URL `/` ведёт в приложение `Dashboard`.

## 🧪 Тесты

```powershell
python manage.py test
```

Тесты есть во всех приложениях (`Accounts`, `Groups`, `Tasks`, `Exams`, `Dashboard`, `Notifications`).

---

*Учебный проект — LMS для IT-академии. Сделано на Django.*
