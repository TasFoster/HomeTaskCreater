from django.contrib import admin
from .models import Group, GroupAnnouncement, GroupResource


@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'teacher', 'student_count', 'created_at')
    search_fields = ('name', 'teacher__username')
    filter_horizontal = ('students',)

    def student_count(self, obj):
        return obj.students.count()
    student_count.short_description = 'Студентов'


@admin.register(GroupAnnouncement)
class GroupAnnouncementAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'group', 'teacher', 'created_at')


@admin.register(GroupResource)
class GroupResourceAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'group', 'uploaded_by', 'created_at')
