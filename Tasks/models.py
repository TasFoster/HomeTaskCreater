from django.db import models
from django.conf import settings


class Task(models.Model):
    PYTHON = 'python'
    CPP = 'cpp'
    CSHARP = 'csharp'
    DJANGO = 'django'
    WINFORMS = 'winforms'
    SUBJECT_CHOICES = [
        (PYTHON, 'Python'),
        (CPP, 'C++'),
        (CSHARP, 'C#'),
        (DJANGO, 'Django'),
        (WINFORMS, 'Windows Forms'),
    ]

    title = models.CharField(max_length=200, verbose_name='Название')
    description = models.TextField(verbose_name='Описание')
    subject = models.CharField(
        max_length=20,
        choices=SUBJECT_CHOICES,
        verbose_name='Предмет',
    )
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_tasks',
        verbose_name='Учитель',
    )
    group = models.ForeignKey(
        'Groups.Group',
        on_delete=models.CASCADE,
        related_name='tasks',
        verbose_name='Группа',
    )
    deadline = models.DateTimeField(verbose_name='Дедлайн')
    max_score = models.PositiveIntegerField(default=100, verbose_name='Макс. балл')
    allow_resubmit = models.BooleanField(default=True, verbose_name='Разрешить пересдачу')
    auto_grade = models.BooleanField(
        default=False,
        verbose_name='Автопроверка',
        help_text='Только для Python-заданий с тест-кейсами',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Задание'
        verbose_name_plural = 'Задания'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.title} [{self.get_subject_display()}]'


class TestCase(models.Model):
    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name='test_cases',
        verbose_name='Задание',
    )
    input_data = models.TextField(blank=True, verbose_name='Входные данные')
    expected_output = models.TextField(verbose_name='Ожидаемый вывод')
    order = models.PositiveIntegerField(default=0, verbose_name='Порядок')

    class Meta:
        verbose_name = 'Тест-кейс'
        verbose_name_plural = 'Тест-кейсы'
        ordering = ['order']

    def __str__(self):
        return f'Тест {self.order} — {self.task.title}'


class Submission(models.Model):
    PENDING = 'pending'
    ACCEPTED = 'accepted'
    REJECTED = 'rejected'
    STATUS_CHOICES = [
        (PENDING, 'На проверке'),
        (ACCEPTED, 'Принято'),
        (REJECTED, 'Отклонено'),
    ]

    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name='submissions',
        verbose_name='Задание',
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='submissions',
        verbose_name='Студент',
    )
    description = models.TextField(blank=True, verbose_name='Описание решения')
    code = models.TextField(blank=True, verbose_name='Код')
    file = models.FileField(
        upload_to='submissions/',
        null=True,
        blank=True,
        verbose_name='Файл',
    )
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default=PENDING,
        verbose_name='Статус',
    )
    score = models.IntegerField(null=True, blank=True, verbose_name='Балл')
    feedback = models.TextField(blank=True, verbose_name='Отзыв учителя')
    attempt_number = models.PositiveIntegerField(default=1, verbose_name='Попытка №')
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'Сдача'
        verbose_name_plural = 'Сдачи'
        ordering = ['-submitted_at']

    def __str__(self):
        return f'{self.student.username} → {self.task.title} (попытка {self.attempt_number})'


class SubmissionComment(models.Model):
    submission = models.ForeignKey(
        Submission,
        on_delete=models.CASCADE,
        related_name='comments',
        verbose_name='Сдача',
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name='Автор',
    )
    text = models.TextField(verbose_name='Текст')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Комментарий'
        verbose_name_plural = 'Комментарии'
        ordering = ['created_at']

    def __str__(self):
        return f'{self.author.username}: {self.text[:50]}'
