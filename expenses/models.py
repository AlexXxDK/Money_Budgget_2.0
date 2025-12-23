from django.db import models
from django.contrib.auth.models import AbstractUser
from django.contrib.auth.models import User
from django.utils.text import slugify  # Для slugs
import uuid  # NEW: Для уникальности (опционально)


class CustomUser(AbstractUser):
    family = models.ForeignKey('Family', on_delete=models.SET_NULL, null=True, blank=True)
    groups = models.ManyToManyField(
        'auth.Group',
        related_name='customuser_groups',
        related_query_name='customuser',
        blank=True,
        verbose_name='группы',
        help_text='Группы, к которым принадлежит пользователь.'
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        related_name='customuser_permissions',
        related_query_name='customuser',
        blank=True,
        verbose_name='права пользователя',
        help_text='Специфические права для этого пользователя.'
    )

    def __str__(self):
        return self.username


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class Family(models.Model):
    name = models.CharField(max_length=100)
    created_by = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='created_families')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Expense(models.Model):
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    date = models.DateTimeField()
    family = models.ForeignKey(Family, on_delete=models.CASCADE, null=True, blank=True)
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, null=True, blank=True)
    slug = models.SlugField(unique=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = f"{self.category.name if self.category else 'uncat'}-{self.amount}-rub-{self.date.strftime('%Y-%m-%d')}"
            slug = slugify(base_slug)[:50]

            unique_slug = slug
            counter = 1
            while Expense.objects.filter(slug=unique_slug).exclude(id=self.id).exists():
                unique_slug = f"{slug}-{counter}"
                counter += 1

            self.slug = unique_slug
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.amount} - {self.category}'


class Achievement(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField()
    condition = models.CharField(max_length=100)  # e.g., "first_expense", "expense_over_1000"
    icon = models.CharField(max_length=100, blank=True)  # Path to icon (e.g., static file)

    def __str__(self):
        return self.name


class UserAchievement(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    achievement = models.ForeignKey(Achievement, on_delete=models.CASCADE)
    earned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'achievement')  # Ensure user can earn an achievement only once

    def __str__(self):
        return f"{self.user.username} - {self.achievement.name}"