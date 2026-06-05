import io
from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.http import HttpResponse
from django.db.models import Count, Avg, Q
from django.views.decorators.http import require_GET

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment

from Groups.models import Group
from Tasks.models import Task, Submission
from Exams.models import ExamResult
from Accounts.models import UserModel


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


class DashboardView(View):
    def get(self, request):
        guard = _require_auth(request)
        if guard:
            return guard
        if request.user.is_teacher():
            return self._teacher_dashboard(request)
        return self._student_dashboard(request)

    def _teacher_dashboard(self, request):
        groups = request.user.owned_groups.annotate(student_count=Count('students'))
        pending_subs = Submission.objects.filter(
            task__teacher=request.user, status=Submission.PENDING
        ).select_related('student', 'task').order_by('-submitted_at')[:10]
        task_counts = Task.objects.filter(teacher=request.user).values('subject').annotate(count=Count('id'))
        return render(request, 'Dashboard/teacher_dashboard.html', {
            'groups': groups,
            'pending_subs': pending_subs,
            'pending_count': Submission.objects.filter(task__teacher=request.user, status=Submission.PENDING).count(),
            'task_counts': {tc['subject']: tc['count'] for tc in task_counts},
            'subject_choices': Task.SUBJECT_CHOICES,
        })

    def _student_dashboard(self, request):
        from django.utils import timezone
        now = timezone.now()
        groups = request.user.enrolled_groups.all()
        all_tasks = Task.objects.filter(group__in=groups)
        submitted_ids = Submission.objects.filter(student=request.user).values_list('task_id', flat=True)
        pending_tasks = all_tasks.exclude(pk__in=submitted_ids).order_by('deadline')
        overdue_tasks = pending_tasks.filter(deadline__lt=now)
        recent_subs = Submission.objects.filter(student=request.user).select_related('task').order_by('-submitted_at')[:10]
        recent_results = ExamResult.objects.filter(student=request.user).select_related('exam').order_by('-taken_at')[:5]
        return render(request, 'Dashboard/student_dashboard.html', {
            'pending_tasks': pending_tasks[:10],
            'overdue_count': overdue_tasks.count(),
            'recent_subs': recent_subs,
            'recent_results': recent_results,
        })


class GroupStatsView(View):
    def get(self, request, pk):
        guard = _require_teacher(request)
        if guard:
            return guard
        group = get_object_or_404(Group, pk=pk, teacher=request.user)
        tasks = list(group.tasks.all())
        students = list(group.students.all())
        sub_map = {}
        for sub in Submission.objects.filter(task__in=tasks).select_related('student', 'task').order_by('-submitted_at'):
            key = (sub.student_id, sub.task_id)
            if key not in sub_map:
                sub_map[key] = sub
        table = []
        for student in students:
            row = {'student': student, 'submissions': []}
            for task in tasks:
                row['submissions'].append(sub_map.get((student.pk, task.pk)))
            exam_avg = ExamResult.objects.filter(student=student, exam__group=group).aggregate(avg=Avg('score'))['avg']
            row['exam_avg'] = round(exam_avg, 1) if exam_avg else None
            table.append(row)
        return render(request, 'Dashboard/group_stats.html', {
            'group': group,
            'tasks': tasks,
            'table': table,
        })


class StudentStatsView(View):
    def get(self, request, pk):
        guard = _require_auth(request)
        if guard:
            return guard
        if request.user.is_student() and request.user.pk != pk:
            return redirect('dashboard')
        if request.user.is_teacher():
            student = get_object_or_404(UserModel, pk=pk, role='student')
        else:
            student = request.user
        submissions = Submission.objects.filter(student=student).select_related('task').order_by('-submitted_at')
        exam_results = ExamResult.objects.filter(student=student).select_related('exam').order_by('-taken_at')
        accepted = submissions.filter(status=Submission.ACCEPTED).count()
        total_sub = submissions.count()
        return render(request, 'Dashboard/student_stats.html', {
            'student': student,
            'submissions': submissions,
            'exam_results': exam_results,
            'accepted_count': accepted,
            'total_sub': total_sub,
        })


class SearchView(View):
    def get(self, request):
        guard = _require_auth(request)
        if guard:
            return guard
        q = request.GET.get('q', '').strip()
        students = []
        tasks = []
        if q:
            if request.user.is_teacher():
                students = UserModel.objects.filter(role='student').filter(
                    Q(username__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q)
                )
                tasks = Task.objects.filter(teacher=request.user, title__icontains=q)
            else:
                groups = request.user.enrolled_groups.all()
                tasks = Task.objects.filter(group__in=groups, title__icontains=q)
        return render(request, 'Dashboard/search_results.html', {
            'q': q,
            'students': students,
            'tasks': tasks,
        })


def export_group_stats_excel(request, pk):
    if not request.user.is_authenticated or not request.user.is_teacher():
        return redirect('login')
    group = get_object_or_404(Group, pk=pk, teacher=request.user)
    tasks = list(group.tasks.all())
    students = list(group.students.all())
    exams = list(group.exams.all())

    sub_map = {}
    for sub in Submission.objects.filter(task__in=tasks).select_related('student', 'task').order_by('-submitted_at'):
        key = (sub.student_id, sub.task_id)
        if key not in sub_map:
            sub_map[key] = sub

    exam_map = {}
    for res in ExamResult.objects.filter(exam__in=exams).select_related('student', 'exam').order_by('-taken_at'):
        key = (res.student_id, res.exam_id)
        if key not in exam_map:
            exam_map[key] = res

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = group.name[:31]

    header_font = Font(bold=True)
    header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
    header_font_white = Font(bold=True, color='FFFFFF')

    headers = ['Студент']
    for task in tasks:
        headers.append(f'{task.title} ({task.get_subject_display()})')
    for exam in exams:
        headers.append(f'Экзамен: {exam.title}')
    headers.append('Ср. балл за задания')

    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font_white
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center')

    STATUS_LABELS = {
        Submission.PENDING: 'На проверке',
        Submission.ACCEPTED: 'Принято',
        Submission.REJECTED: 'Отклонено',
    }

    for row_idx, student in enumerate(students, 2):
        ws.cell(row=row_idx, column=1, value=student.get_full_name() or student.username)
        scores = []
        for col_idx, task in enumerate(tasks, 2):
            sub = sub_map.get((student.pk, task.pk))
            if sub:
                label = STATUS_LABELS.get(sub.status, sub.status)
                if sub.score is not None:
                    label = f'{label} ({sub.score}/{task.max_score})'
                    scores.append(sub.score)
                ws.cell(row=row_idx, column=col_idx, value=label)
            else:
                ws.cell(row=row_idx, column=col_idx, value='—')
        for col_idx, exam in enumerate(exams, 2 + len(tasks)):
            res = exam_map.get((student.pk, exam.pk))
            if res:
                ws.cell(row=row_idx, column=col_idx, value=f'{res.score}/{res.total} ({res.percentage()}%)')
            else:
                ws.cell(row=row_idx, column=col_idx, value='—')
        avg = round(sum(scores) / len(scores), 1) if scores else '—'
        ws.cell(row=row_idx, column=len(headers), value=avg)

    for col in ws.columns:
        max_len = max((len(str(cell.value or '')) for cell in col), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 40)

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="{group.name}_stats.xlsx"'
    wb.save(response)
    return response
