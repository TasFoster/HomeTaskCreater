# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Common Commands

```powershell
# Activate virtual environment (PowerShell)
.\venv\Scripts\Activate.ps1

# Django commands (run with venv active)
python manage.py runserver          # Start dev server at http://127.0.0.1:8000
python manage.py makemigrations     # Generate migrations after model changes
python manage.py migrate            # Apply migrations
python manage.py shell              # Django interactive shell
python manage.py createsuperuser    # Create admin user

# First-time setup
python -m venv venv
.\venv\Scripts\pip install -r requirements.txt
```

Superuser credentials: `admin` / `admin123` (role=teacher)

## Architecture Overview

Django 6.0 LMS for IT Academy. 6 custom apps, SQLite, Bootstrap 5, vanilla JS.

**AUTH_USER_MODEL** = `Accounts.UserModel` (AbstractUser + `role` field + `avatar`). Access control is inline guards only — no decorators, no mixins:
```python
if not request.user.is_authenticated: return redirect('login')
if not request.user.is_teacher():     return redirect('dashboard')
obj = get_object_or_404(Model, pk=pk, teacher=request.user)  # ownership check
```

**Role methods:** `user.is_teacher()` / `user.is_student()` — use these everywhere.

## App Responsibilities

| App | Purpose | Key Models |
|-----|---------|-----------|
| `Accounts` | Auth, profile | `UserModel` |
| `Groups` | Groups, resources, announcements | `Group`, `GroupAnnouncement`, `GroupResource` |
| `Tasks` | Assignments, auto-grading | `Task`, `TestCase`, `Submission`, `SubmissionComment` |
| `Exams` | Timed multiple-choice exams | `Exam`, `Question`, `AnswerChoice`, `ExamResult`, `StudentAnswer` |
| `Dashboard` | Stats, Excel export, search | (no models) |
| `Notifications` | On-site bell notifications | `Notification` |

Root URL `/` → `Dashboard` app. Groups referenced as `'Groups.Group'` (string) to avoid collision with Django's built-in `auth.Group`.

## Key Patterns

**Notifications** — always use the utility, never create directly:
```python
from Notifications.utils import send_notification
send_notification(recipient=user, title='...', text='...', url='/tasks/42/')
```
The context processor `Core.context_processors.notifications_count` injects `unread_count` into every template (used for the navbar bell badge).

**Multiple attempts** — `Submission` and `ExamResult` have NO `unique_together`. Both have an `attempt_number` field. When creating a new submission:
```python
last = Submission.objects.filter(task=task, student=request.user).order_by('-attempt_number').first()
attempt_number = (last.attempt_number + 1) if last else 1
```

**Auto-grading Python code** — `Tasks/views.py` contains `_run_python_code(code, input_data, timeout=5)` which writes to a temp file, runs via `subprocess`, and deletes the file. Score = (passing tests / total tests) × max_score. Only available for tasks where `task.auto_grade=True` and `task.subject='python'`.

**Exam timer** — `localStorage` stores `exam_start_{exam_pk}` timestamp. JS auto-submits at 0. Server validates `(now - start) <= time_limit + 30s` on POST.

**API endpoints** — function views returning `JsonResponse`. Used for: notification list/read, add comment, run tests, add/delete exam questions, add/remove group students.

**Excel export** — `Dashboard/views.py::export_group_stats_excel` uses `openpyxl`. Teacher-only view.

## Static Files

```
static/css/base.css         — global styles (Bootstrap 5 via CDN + overrides)
static/js/notifications.js  — notification bell dropdown, fetch-based
```

Templates live inside each app: `AppName/templates/AppName/template_name.html`. Base template: `templates/base.html`.

## Dependencies

`requirements.txt` lists the 3 direct deps: `django`, `pillow`, `openpyxl`. Virtual environment is at `venv/` (excluded from git). `subprocess` and `tempfile` are stdlib (used for Python auto-grading).
