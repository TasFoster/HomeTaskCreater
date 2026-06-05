from django.urls import path
from . import views

urlpatterns = [
    path('', views.DashboardView.as_view(), name='dashboard'),
    path('group/<int:pk>/stats/', views.GroupStatsView.as_view(), name='group_stats'),
    path('student/<int:pk>/stats/', views.StudentStatsView.as_view(), name='student_stats'),
    path('export/group/<int:pk>/', views.export_group_stats_excel, name='export_group_stats'),
    path('search/', views.SearchView.as_view(), name='search'),
]
