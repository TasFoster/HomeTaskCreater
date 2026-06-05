from django.urls import path
from . import views

urlpatterns = [
    path('', views.TaskListView.as_view(), name='task_list'),
    path('create/', views.TaskCreateView.as_view(), name='task_create'),
    path('<int:pk>/', views.TaskDetailView.as_view(), name='task_detail'),
    path('<int:pk>/edit/', views.TaskEditView.as_view(), name='task_edit'),
    path('<int:pk>/delete/', views.TaskDeleteView.as_view(), name='task_delete'),
    path('<int:pk>/submit/', views.SubmissionCreateView.as_view(), name='submission_create'),
    path('<int:pk>/test-cases/', views.TestCasesView.as_view(), name='task_test_cases'),
    path('submissions/<int:pk>/', views.SubmissionDetailView.as_view(), name='submission_detail'),
    path('submissions/<int:pk>/review/', views.SubmissionReviewView.as_view(), name='submission_review'),
    path('api/submissions/<int:pk>/comment/', views.api_add_comment, name='api_add_comment'),
    path('api/submissions/<int:pk>/run-tests/', views.api_run_tests, name='api_run_tests'),
]
