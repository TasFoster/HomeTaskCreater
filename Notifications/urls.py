from django.urls import path
from . import views

urlpatterns = [
    path('', views.NotificationListView.as_view(), name='notification_list'),
    path('api/list/', views.api_notification_list, name='api_notification_list'),
    path('api/<int:pk>/read/', views.api_mark_read, name='api_mark_read'),
    path('api/read-all/', views.api_read_all, name='api_read_all'),
]
