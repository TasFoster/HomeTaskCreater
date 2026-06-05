from django.contrib import admin
from .models import Exam, Question, AnswerChoice, ExamResult, StudentAnswer


class AnswerChoiceInline(admin.TabularInline):
    model = AnswerChoice
    extra = 4


class QuestionInline(admin.StackedInline):
    model = Question
    extra = 0


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'teacher', 'group', 'time_limit', 'max_attempts', 'is_active')
    list_filter = ('is_active', 'group')
    inlines = [QuestionInline]


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('id', 'exam', 'text', 'order')
    inlines = [AnswerChoiceInline]


@admin.register(ExamResult)
class ExamResultAdmin(admin.ModelAdmin):
    list_display = ('id', 'student', 'exam', 'score', 'total', 'attempt_number', 'taken_at')
    list_filter = ('exam',)
