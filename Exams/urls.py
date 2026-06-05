from django.urls import path
from . import views

urlpatterns = [
    path('', views.ExamListView.as_view(), name='exam_list'),
    path('create/', views.ExamCreateView.as_view(), name='exam_create'),
    path('<int:pk>/', views.ExamDetailView.as_view(), name='exam_detail'),
    path('<int:pk>/edit/', views.ExamEditView.as_view(), name='exam_edit'),
    path('<int:pk>/delete/', views.ExamDeleteView.as_view(), name='exam_delete'),
    path('<int:pk>/take/', views.ExamTakeView.as_view(), name='exam_take'),
    path('<int:pk>/result/<int:result_pk>/', views.ExamResultView.as_view(), name='exam_result'),
    path('api/<int:exam_pk>/add-question/', views.api_add_question, name='api_add_question'),
    path('api/question/<int:q_pk>/delete/', views.api_delete_question, name='api_delete_question'),
]
