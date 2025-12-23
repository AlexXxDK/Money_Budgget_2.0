import pandas as pd
from .models import Expense


def generate_recommendations():
    expenses = Expense.objects.all()
    df = pd.DataFrame(list(expenses.values('amount', 'category__name', 'date')))

    category_sums = df.groupby('category__name')['amount'].sum()

    max_category = category_sums.idxmax()

    recommendation = f"Рекомендуем уменьшить расходы на категорию '{max_category}', так как это самая затратная категория."
    return recommendation
