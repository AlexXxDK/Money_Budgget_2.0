from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('home/', views.home, name='home'),
    path('add/', views.add_expense, name='add_expense'),
    path('statistics/', views.statistics, name='statistics'),
    path('transaction-history/', views.transaction_history, name='transaction_history'),
    path('add-category/', views.add_category, name='add_category'),
    path('delete-category/<int:category_id>/', views.delete_category, name='delete_category'),
    path('faq/', views.faq, name='faq'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('family/', views.family_account, name='family_account'),
    path('test-performance/', views.test_performance, name='test_performance'),
    path('expense/<slug:slug>/', views.expense_detail, name='expense_detail'),
]