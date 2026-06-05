from django.db import models
from django.conf import settings


class Exam(models.Model):
    title = models.CharField(max_length=200, verbose_name='Название')
    description = models.TextField(blank=True, verbose_name='Описание')
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_exams',
        verbose_name='Учитель',
    )
    group = models.ForeignKey(
        'Groups.Group',
        on_delete=models.CASCADE,
        related_name='exams',
        verbose_name='Группа',
    )
    time_limit = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name='Время (минут)',
        help_text='Оставьте пустым для неограниченного времени',
    )
    max_attempts = models.PositiveIntegerField(default=1, verbose_name='Макс. попыток')
    is_active = models.BooleanField(default=True, verbose_name='Активен')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Экзамен'
        verbose_name_plural = 'Экзамены'
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class Question(models.Model):
    exam = models.ForeignKey(
        Exam,
        on_delete=models.CASCADE,
        related_name='questions',
        verbose_name='Экзамен',
    )
    text = models.TextField(verbose_name='Вопрос')
    order = models.PositiveIntegerField(default=0, verbose_name='Порядок')

    class Meta:
        verbose_name = 'Вопрос'
        verbose_name_plural = 'Вопросы'
        ordering = ['order']

    def __str__(self):
        return f'Вопрос {self.order}: {self.text[:60]}'


class AnswerChoice(models.Model):
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='choices',
        verbose_name='Вопрос',
    )
    text = models.CharField(max_length=500, verbose_name='Вариант ответа')
    is_correct = models.BooleanField(default=False, verbose_name='Правильный')

    class Meta:
        verbose_name = 'Вариант ответа'
        verbose_name_plural = 'Варианты ответов'

    def __str__(self):
        mark = '✓' if self.is_correct else '✗'
        return f'[{mark}] {self.text}'


class ExamResult(models.Model):
    exam = models.ForeignKey(
        Exam,
        on_delete=models.CASCADE,
        related_name='results',
        verbose_name='Экзамен',
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='exam_results',
        verbose_name='Студент',
    )
    score = models.PositiveIntegerField(default=0, verbose_name='Правильных')
    total = models.PositiveIntegerField(default=0, verbose_name='Всего вопросов')
    attempt_number = models.PositiveIntegerField(default=1, verbose_name='Попытка №')
    taken_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Результат экзамена'
        verbose_name_plural = 'Результаты экзаменов'
        ordering = ['-taken_at']

    def __str__(self):
        return f'{self.student.username} — {self.exam.title}: {self.score}/{self.total}'

    def percentage(self):
        if self.total == 0:
            return 0
        return round((self.score / self.total) * 100)


class StudentAnswer(models.Model):
    result = models.ForeignKey(
        ExamResult,
        on_delete=models.CASCADE,
        related_name='answers',
        verbose_name='Результат',
    )
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        verbose_name='Вопрос',
    )
    chosen_choice = models.ForeignKey(
        AnswerChoice,
        on_delete=models.CASCADE,
        verbose_name='Выбранный ответ',
    )

    class Meta:
        verbose_name = 'Ответ студента'
        verbose_name_plural = 'Ответы студентов'
        unique_together = ('result', 'question')
