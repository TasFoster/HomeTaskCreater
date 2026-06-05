import json
from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.http import JsonResponse
from django.contrib import messages
from django.views.decorators.http import require_POST
from .models import Exam, Question, AnswerChoice, ExamResult, StudentAnswer
from .forms import ExamForm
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


class ExamListView(View):
    def get(self, request):
        guard = _require_auth(request)
        if guard:
            return guard
        if request.user.is_teacher():
            exams = Exam.objects.filter(teacher=request.user)
        else:
            groups = request.user.enrolled_groups.all()
            exams = Exam.objects.filter(group__in=groups, is_active=True)
        results_map = {}
        if request.user.is_student():
            for r in ExamResult.objects.filter(student=request.user):
                results_map[r.exam_id] = results_map.get(r.exam_id, 0) + 1
        return render(request, 'Exams/exam_list.html', {
            'exams': exams,
            'results_map': results_map,
        })


class ExamCreateView(View):
    def get(self, request):
        guard = _require_teacher(request)
        if guard:
            return guard
        form = ExamForm(teacher=request.user)
        return render(request, 'Exams/exam_form.html', {'form': form, 'title': 'Создать экзамен'})

    def post(self, request):
        guard = _require_teacher(request)
        if guard:
            return guard
        form = ExamForm(request.POST, teacher=request.user)
        if form.is_valid():
            exam = form.save(commit=False)
            exam.teacher = request.user
            exam.save()
            for student in exam.group.students.all():
                send_notification(
                    recipient=student,
                    title=f'Новый экзамен: {exam.title}',
                    text=f'В группе «{exam.group.name}» доступен новый экзамен.',
                    url=f'/exams/{exam.pk}/',
                )
            return redirect('exam_detail', pk=exam.pk)
        return render(request, 'Exams/exam_form.html', {'form': form, 'title': 'Создать экзамен'})


class ExamDetailView(View):
    def get(self, request, pk):
        guard = _require_auth(request)
        if guard:
            return guard
        exam = get_object_or_404(Exam, pk=pk)
        if request.user.is_teacher():
            if exam.teacher != request.user:
                return redirect('exam_list')
            questions = exam.questions.prefetch_related('choices').all()
            results = exam.results.select_related('student').order_by('-taken_at')
            return render(request, 'Exams/exam_detail.html', {
                'exam': exam,
                'questions': questions,
                'results': results,
            })
        else:
            attempt_count = ExamResult.objects.filter(exam=exam, student=request.user).count()
            last_result = ExamResult.objects.filter(exam=exam, student=request.user).order_by('-taken_at').first()
            can_take = attempt_count < exam.max_attempts
            return render(request, 'Exams/exam_detail.html', {
                'exam': exam,
                'attempt_count': attempt_count,
                'can_take': can_take,
                'last_result': last_result,
            })


class ExamEditView(View):
    def get(self, request, pk):
        guard = _require_teacher(request)
        if guard:
            return guard
        exam = get_object_or_404(Exam, pk=pk, teacher=request.user)
        form = ExamForm(instance=exam, teacher=request.user)
        return render(request, 'Exams/exam_form.html', {'form': form, 'exam': exam, 'title': 'Редактировать экзамен'})

    def post(self, request, pk):
        guard = _require_teacher(request)
        if guard:
            return guard
        exam = get_object_or_404(Exam, pk=pk, teacher=request.user)
        form = ExamForm(request.POST, instance=exam, teacher=request.user)
        if form.is_valid():
            form.save()
            return redirect('exam_detail', pk=exam.pk)
        return render(request, 'Exams/exam_form.html', {'form': form, 'exam': exam, 'title': 'Редактировать экзамен'})


class ExamDeleteView(View):
    def post(self, request, pk):
        guard = _require_teacher(request)
        if guard:
            return guard
        exam = get_object_or_404(Exam, pk=pk, teacher=request.user)
        exam.delete()
        messages.success(request, 'Экзамен удалён.')
        return redirect('exam_list')


class ExamTakeView(View):
    def get(self, request, pk):
        guard = _require_auth(request)
        if guard:
            return guard
        if request.user.is_teacher():
            return redirect('exam_detail', pk=pk)
        exam = get_object_or_404(Exam, pk=pk, is_active=True)
        if request.user not in exam.group.students.all():
            return redirect('exam_list')
        attempt_count = ExamResult.objects.filter(exam=exam, student=request.user).count()
        if attempt_count >= exam.max_attempts:
            last = ExamResult.objects.filter(exam=exam, student=request.user).order_by('-taken_at').first()
            return redirect('exam_result', pk=exam.pk, result_pk=last.pk)
        questions = exam.questions.prefetch_related('choices').all()
        return render(request, 'Exams/exam_take.html', {'exam': exam, 'questions': questions})

    def post(self, request, pk):
        guard = _require_auth(request)
        if guard:
            return guard
        if request.user.is_teacher():
            return redirect('exam_detail', pk=pk)
        exam = get_object_or_404(Exam, pk=pk, is_active=True)
        if request.user not in exam.group.students.all():
            return redirect('exam_list')
        attempt_count = ExamResult.objects.filter(exam=exam, student=request.user).count()
        if attempt_count >= exam.max_attempts:
            last = ExamResult.objects.filter(exam=exam, student=request.user).order_by('-taken_at').first()
            return redirect('exam_result', pk=exam.pk, result_pk=last.pk)
        questions = list(exam.questions.prefetch_related('choices').all())
        score = 0
        result = ExamResult.objects.create(
            exam=exam,
            student=request.user,
            score=0,
            total=len(questions),
            attempt_number=attempt_count + 1,
        )
        for q in questions:
            choice_id = request.POST.get(f'question_{q.pk}')
            if choice_id:
                try:
                    choice = q.choices.get(pk=choice_id)
                    StudentAnswer.objects.create(result=result, question=q, chosen_choice=choice)
                    if choice.is_correct:
                        score += 1
                except AnswerChoice.DoesNotExist:
                    pass
        result.score = score
        result.save()
        return redirect('exam_result', pk=exam.pk, result_pk=result.pk)


class ExamResultView(View):
    def get(self, request, pk, result_pk):
        guard = _require_auth(request)
        if guard:
            return guard
        exam = get_object_or_404(Exam, pk=pk)
        result = get_object_or_404(ExamResult, pk=result_pk, exam=exam)
        if request.user.is_student() and result.student != request.user:
            return redirect('exam_list')
        if request.user.is_teacher() and exam.teacher != request.user:
            return redirect('exam_list')
        answers = result.answers.select_related('question', 'chosen_choice').all()
        all_attempts = ExamResult.objects.filter(exam=exam, student=result.student).order_by('attempt_number')
        return render(request, 'Exams/exam_result.html', {
            'exam': exam,
            'result': result,
            'answers': answers,
            'all_attempts': all_attempts,
        })


@require_POST
def api_add_question(request, exam_pk):
    if not request.user.is_authenticated or not request.user.is_teacher():
        return JsonResponse({'error': 'Forbidden'}, status=403)
    exam = get_object_or_404(Exam, pk=exam_pk, teacher=request.user)
    data = json.loads(request.body)
    q_text = data.get('text', '').strip()
    choices = data.get('choices', [])
    if not q_text or len(choices) < 2:
        return JsonResponse({'error': 'Нужен текст вопроса и минимум 2 варианта'}, status=400)
    order = exam.questions.count() + 1
    question = Question.objects.create(exam=exam, text=q_text, order=order)
    for c in choices:
        AnswerChoice.objects.create(
            question=question,
            text=c.get('text', ''),
            is_correct=c.get('is_correct', False),
        )
    return JsonResponse({
        'id': question.pk,
        'text': question.text,
        'order': question.order,
        'choices': [{'id': ch.pk, 'text': ch.text, 'is_correct': ch.is_correct} for ch in question.choices.all()],
    })


@require_POST
def api_delete_question(request, q_pk):
    if not request.user.is_authenticated or not request.user.is_teacher():
        return JsonResponse({'error': 'Forbidden'}, status=403)
    question = get_object_or_404(Question, pk=q_pk, exam__teacher=request.user)
    question.delete()
    return JsonResponse({'status': 'ok'})
