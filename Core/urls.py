from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('Accounts.urls')),
    path('groups/', include('Groups.urls')),
    path('tasks/', include('Tasks.urls')),
    path('exams/', include('Exams.urls')),
    path('notifications/', include('Notifications.urls')),
    path('', include('Dashboard.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
