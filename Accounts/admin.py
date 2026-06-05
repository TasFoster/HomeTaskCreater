from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import UserModel


@admin.register(UserModel)
class UserModelAdmin(UserAdmin):
    list_display = ('id', 'username', 'email', 'role', 'is_staff')
    list_filter = ('role', 'is_staff')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    fieldsets = UserAdmin.fieldsets + (
        ('Роль и аватар', {'fields': ('role', 'avatar')}),
    )
