from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, Category, Expense, Family

# Сначала отменим регистрацию стандартной модели User (если она была зарегистрирована)
# admin.site.unregister(User)  # Раскомментируйте если получаете ошибку о дублировании

# Регистрируем кастомную модель пользователя
@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff')
    list_filter = ('is_staff', 'is_superuser', 'is_active', 'groups')
    search_fields = ('username', 'first_name', 'last_name', 'email')
    ordering = ('username',)

# Регистрируем остальные модели
@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ('amount', 'category', 'date')
    list_filter = ('category',)

admin.site.register(Category)
admin.site.register(Family)