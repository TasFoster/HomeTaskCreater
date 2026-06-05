import json
import os
import subprocess
import tempfile
from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.http import JsonResponse
from django.contrib import messages
from django.utils import timezone
from django.views.decorators.http import require_POST
from .models import Task, Submission, SubmissionComment, TestCase
from .forms import TaskForm, SubmissionForm, SubmissionReviewForm, TestCaseFormSet
from Notifications.utils import send_notification


def _require_teacher(request):
    if not request.user.is_authenticated:
        return redirect('login')
    if not request.user.is_teacher():
        return redirect('dashboard')
    return None


def _require_auth(request):
    if not request.user.is_authenticated:
        return redirect('login')
    return None


class TaskListView(View):
    def get(self, request):
        guard = _require_auth(request)
        if guard:
            return guard
        subject = request.GET.get('subject', '')
        if request.user.is_teacher():
            tasks = Task.objects.filter(teacher=request.user)
            if subject:
                tasks = tasks.filter(subject=subject)
        else:
            groups = request.user.enrolled_groups.all()
            tasks = Task.objects.filter(group__in=groups).order_by('deadline')
            if subject:
                tasks = tasks.filter(subject=subject)
        return render(request, 'Tasks/task_list.html', {
            'tasks': tasks,
            'subject_filter': subject,
            'subject_choices': Task.SUBJECT_CHOICES,
        })


class TaskCreateView(View):
    def get(self, request):
        guard = _require_teacher(request)
        if guard:
            return guard
        form = TaskForm(teacher=request.user)
        return render(request, 'Tasks/task_form.html', {'form': form, 'title': 'Создать задание'})

    def post(self, request):
        guard = _require_teacher(request)
        if guard:
            return guard
        form = TaskForm(request.POST, teacher=request.user)
        if form.is_valid():
            task = form.save(commit=False)
            task.teacher = request.user
            task.save()
            for student in task.group.students.all():
                send_notification(
                    recipient=student,
                    title=f'Новое задание: {task.title}',
                    text=f'В группе «{task.group.name}» новое задание по {task.get_subject_display()}.',
                    url=f'/tasks/{task.pk}/',
                )
            return redirect('task_detail', pk=task.pk)
        return render(request, 'Tasks/task_form.html', {'form': form, 'title': 'Создать задание'})


class TaskDetailView(View):
    def get(self, request, pk):
        guard = _require_auth(request)
        if guard:
            return guard
        task = get_object_or_404(Task, pk=pk)
        if request.user.is_teacher():
            if task.teacher != request.user:
                return redirect('task_list')
            submissions = task.submissions.select_related('student').order_by('-submitted_at')
            return render(request, 'Tasks/task_detail.html', {'task': task, 'submissions': submissions})
        else:
            my_submissions = task.submissions.filter(student=request.user).order_by('-attempt_number')
            can_submit = task.allow_resubmit or not my_submissions.exists()
            return render(request, 'Tasks/task_detail.html', {
                'task': task,
                'my_submissions': my_submissions,
                'can_submit': can_submit,
            })


class TaskEditView(View):
    def get(self, request, pk):
        guard = _require_teacher(request)
        if guard:
            return guard
        task = get_object_or_404(Task, pk=pk, teacher=request.user)
        form = TaskForm(instance=task, teacher=request.user)
        return render(request, 'Tasks/task_form.html', {'form': form, 'task': task, 'title': 'Редактировать задание'})

    def post(self, request, pk):
        guard = _require_teacher(request)
        if guard:
            return guard
        task = get_object_or_404(Task, pk=pk, teacher=request.user)
        form = TaskForm(request.POST, instance=task, teacher=request.user)
        if form.is_valid():
            form.save()
            return redirect('task_detail', pk=task.pk)
        return render(request, 'Tasks/task_form.html', {'form': form, 'task': task, 'title': 'Редактировать задание'})


class TaskDeleteView(View):
    def post(self, request, pk):
        guard = _require_teacher(request)
        if guard:
            return guard
        task = get_object_or_404(Task, pk=pk, teacher=request.user)
        task.delete()
        messages.success(request, 'Задание удалено.')
        return redirect('task_list')


class TestCasesView(View):
    def get(self, request, pk):
        guard = _require_teacher(request)
        if guard:
            return guard
        task = get_object_or_404(Task, pk=pk, teacher=request.user)
        formset = TestCaseFormSet(queryset=task.test_cases.all())
        return render(request, 'Tasks/test_cases.html', {'task': task, 'formset': formset})

    def post(self, request, pk):
        guard = _require_teacher(request)
        if guard:
            return guard
        task = get_object_or_404(Task, pk=pk, teacher=request.user)
        formset = TestCaseFormSet(request.POST, queryset=task.test_cases.all())
        if formset.is_valid():
            instances = formset.save(commit=False)
            for obj in formset.deleted_objects:
                obj.delete()
            for inst in instances:
                inst.task = task
                inst.save()
            messages.success(request, 'Тест-кейсы сохранены.')
            return redirect('task_detail', pk=task.pk)
        return render(request, 'Tasks/test_cases.html', {'task': task, 'formset': formset})


class SubmissionCreateView(View):
    def get(self, request, pk):
        guard = _require_auth(request)
        if guard:
            return guard
        if request.user.is_teacher():
            return redirect('task_detail', pk=pk)
        task = get_object_or_404(Task, pk=pk)
        if request.user not in task.group.students.all():
            return redirect('task_list')
        last = task.submissions.filter(student=request.user).order_by('-attempt_number').first()
        if last and not task.allow_resubmit:
            messages.warning(request, 'Пересдача не разрешена для этого задания.')
            return redirect('task_detail', pk=pk)
        return render(request, 'Tasks/submission_form.html', {'form': SubmissionForm(), 'task': task})

    def post(self, request, pk):
        guard = _require_auth(request)
        if guard:
            return guard
        if request.user.is_teacher():
            return redirect('task_detail', pk=pk)
        task = get_object_or_404(Task, pk=pk)
        if request.user not in task.group.students.all():
            return redirect('task_list')
        form = SubmissionForm(request.POST, request.FILES)
        if form.is_valid():
            sub = form.save(commit=False)
            sub.task = task
            sub.student = request.user
            last = task.submissions.filter(student=request.user).order_by('-attempt_number').first()
            sub.attempt_number = (last.attempt_number + 1) if last else 1
            sub.save()
            send_notification(
                recipient=task.teacher,
                title=f'Новая сдача: {task.title}',
                text=f'Студент {request.user.username} сдал задание «{task.title}» (попытка {sub.attempt_number}).',
                url=f'/tasks/submissions/{sub.pk}/',
            )
            if task.auto_grade and task.subject == Task.PYTHON and task.test_cases.exists():
                _run_auto_grade(sub, task)
            messages.success(request, 'Задание сдано!')
            return redirect('task_detail', pk=pk)
        return render(request, 'Tasks/submission_form.html', {'form': form, 'task': task})


def _run_python_code(code, input_data, timeout=5):
    with tempfile.NamedTemporaryFile(suffix='.py', mode='w', delete=False, encoding='utf-8') as f:
        f.write(code)
        tmp_path = f.name
    try:
        result = subprocess.run(
            ['python', tmp_path],
            input=input_data,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return result.stdout.strip(), result.returncode
    except subprocess.TimeoutExpired:
        return 'TIMEOUT', -1
    finally:
        os.unlink(tmp_path)


def _run_auto_grade(submission, task):
    test_cases = list(task.test_cases.order_by('order'))
    passed = 0
    for tc in test_cases:
        stdout, code = _run_python_code(submission.code, tc.input_data)
        if code == 0 and stdout == tc.expected_output.strip():
            passed += 1
    total = len(test_cases)
    submission.score = round((passed / total) * task.max_score) if total > 0 else 0
    submission.status = Submission.ACCEPTED if passed == total else Submission.REJECTED
    submission.feedback = f'Автопроверка: {passed}/{total} тест-кейсов пройдено.'
    submission.reviewed_at = timezone.now()
    submission.save()


class SubmissionDetailView(View):
    def get(self, request, pk):
        guard = _require_auth(request)
        if guard:
            return guard
        sub = get_object_or_404(Submission, pk=pk)
        if request.user.is_student() and sub.student != request.user:
            return redirect('task_list')
        if request.user.is_teacher() and sub.task.teacher != request.user:
            return redirect('task_list')
        return render(request, 'Tasks/submission_detail.html', {
            'submission': sub,
            'comments': sub.comments.all(),
        })


class SubmissionReviewView(View):
    def get(self, request, pk):
        guard = _require_teacher(request)
        if guard:
            return guard
        sub = get_object_or_404(Submission, pk=pk, task__teacher=request.user)
        form = SubmissionReviewForm(instance=sub)
        return render(request, 'Tasks/submission_review.html', {'form': form, 'submission': sub})

    def post(self, request, pk):
        guard = _require_teacher(request)
        if guard:
            return guard
        sub = get_object_or_404(Submission, pk=pk, task__teacher=request.user)
        form = SubmissionReviewForm(request.POST, instance=sub)
        if form.is_valid():
            reviewed = form.save(commit=False)
            reviewed.reviewed_at = timezone.now()
            reviewed.save()
            send_notification(
                recipient=sub.student,
                title=f'Задание проверено: {sub.task.title}',
                text=f'Ваша сдача задания «{sub.task.title}» проверена. Статус: {sub.get_status_display()}.',
                url=f'/tasks/submissions/{sub.pk}/',
            )
            messages.success(request, 'Сдача проверена.')
            return redirect('submission_detail', pk=sub.pk)
        return render(request, 'Tasks/submission_review.html', {'form': form, 'submission': sub})


@require_POST
def api_add_comment(request, pk):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Не авторизован'}, status=403)
    sub = get_object_or_404(Submission, pk=pk)
    if request.user.is_student() and sub.student != request.user:
        return JsonResponse({'error': 'Forbidden'}, status=403)
    if request.user.is_teacher() and sub.task.teacher != request.user:
        return JsonResponse({'error': 'Forbidden'}, status=403)
    data = json.loads(request.body)
    text = data.get('text', '').strip()
    if not text:
        return JsonResponse({'error': 'Пустой комментарий'}, status=400)
    comment = SubmissionComment.objects.create(submission=sub, author=request.user, text=text)
    other = sub.student if request.user.is_teacher() else sub.task.teacher
    send_notification(
        recipient=other,
        title='Новый комментарий к сдаче',
        text=f'{request.user.username}: {text[:100]}',
        url=f'/tasks/submissions/{sub.pk}/',
    )
    return JsonResponse({
        'id': comment.pk,
        'author': request.user.username,
        'text': comment.text,
        'created_at': comment.created_at.strftime('%d.%m.%Y %H:%M'),
    })


@require_POST
def api_run_tests(request, pk):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Не авторизован'}, status=403)
    sub = get_object_or_404(Submission, pk=pk)
    if request.user.is_teacher() and sub.task.teacher != request.user:
        return JsonResponse({'error': 'Forbidden'}, status=403)
    task = sub.task
    if task.subject != Task.PYTHON:
        return JsonResponse({'error': 'Автопроверка только для Python'}, status=400)
    test_cases = list(task.test_cases.order_by('order'))
    if not test_cases:
        return JsonResponse({'error': 'Нет тест-кейсов'}, status=400)
    results = []
    passed = 0
    for tc in test_cases:
        stdout, code = _run_python_code(sub.code, tc.input_data)
        ok = code == 0 and stdout == tc.expected_output.strip()
        if ok:
            passed += 1
        results.append({'input': tc.input_data, 'expected': tc.expected_output, 'got': stdout, 'passed': ok})
    total = len(test_cases)
    score = round((passed / total) * task.max_score) if total > 0 else 0
    sub.score = score
    sub.status = Submission.ACCEPTED if passed == total else Submission.REJECTED
    sub.feedback = f'Автопроверка: {passed}/{total} тест-кейсов пройдено.'
    sub.reviewed_at = timezone.now()
    sub.save()
    return JsonResponse({'passed': passed, 'total': total, 'score': score, 'results': results})
