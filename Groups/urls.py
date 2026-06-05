from django.urls import path
from . import views

urlpatterns = [
    path('', views.GroupListView.as_view(), name='group_list'),
    path('create/', views.GroupCreateView.as_view(), name='group_create'),
    path('<int:pk>/', views.GroupDetailView.as_view(), name='group_detail'),
    path('<int:pk>/edit/', views.GroupEditView.as_view(), name='group_edit'),
    path('<int:pk>/delete/', views.GroupDeleteView.as_view(), name='group_delete'),
    path('<int:pk>/announce/create/', views.AnnouncementCreateView.as_view(), name='announcement_create'),
    path('<int:pk>/resources/upload/', views.ResourceUploadView.as_view(), name='resource_upload'),
    path('api/<int:pk>/add-student/', views.api_add_student, name='api_group_add_student'),
    path('api/<int:pk>/remove-student/', views.api_remove_student, name='api_group_remove_student'),
]
