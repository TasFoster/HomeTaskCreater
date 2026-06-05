from django.contrib import admin
from .models import Task, TestCase, Submission, SubmissionComment


class TestCaseInline(admin.TabularInline):
    model = TestCase
    extra = 1


class SubmissionInline(admin.TabularInline):
    model = Submission
    extra = 0
    readonly_fields = ('student', 'status', 'score', 'attempt_number', 'submitted_at')
    fields = ('student', 'attempt_number', 'status', 'score', 'submitted_at')


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'subject', 'teacher', 'group', 'deadline', 'auto_grade')
    list_filter = ('subject', 'auto_grade', 'group')
    search_fields = ('title', 'teacher__username')
    inlines = [TestCaseInline, SubmissionInline]


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ('id', 'student', 'task', 'attempt_number', 'status', 'score', 'submitted_at')
    list_filter = ('status',)
    search_fields = ('student__username', 'task__title')


@admin.register(SubmissionComment)
class SubmissionCommentAdmin(admin.ModelAdmin):
    list_display = ('id', 'author', 'submission', 'created_at')
