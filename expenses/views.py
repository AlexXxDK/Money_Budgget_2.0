import pandas as pd
import base64
import matplotlib.pyplot as plt
import seaborn as sns
import matplotlib
from io import BytesIO
import time
from django.core.cache import cache
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404
from django.db.models import Sum
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth import get_user_model
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from .forms import ExpenseForm, CategoryForm, RegisterForm, LoginForm
from .models import Expense, Category, Family, CustomUser
from .forecast import forecast_expenses
from .recommender import generate_recommendations
from .forms import FamilyForm, AddMemberForm

matplotlib.use('Agg')

def index(request):
    return render(request, 'expenses/index.html')

@login_required
def home(request):
    return render(request, 'expenses/home.html')

def add_expense(request):
    if request.method == 'POST':
        form = ExpenseForm(request.POST)
        if form.is_valid():
            expense = form.save(commit=False)
            expense.family = request.user.family
            expense.user = request.user
            expense.save()
            return redirect('add_expense')
    else:
        form = ExpenseForm()
    return render(request, 'expenses/add_expense.html', {'form': form})

@login_required
def expense_detail(request, slug):
    expense = get_object_or_404(Expense, slug=slug, user=request.user)
    meta_context = {
        'title': f'Расход: {expense.amount} руб. - {expense.category.name}',
        'description': f'Детали расхода от {expense.date}: {expense.amount} руб. в категории {expense.category.name}.',
        'og_title': f'Расход: {expense.amount} руб.',
        'og_description': f'Детали: {expense.amount} руб. {expense.date}.',
        'og_type': 'article',
        'og_url': request.build_absolute_uri(),
        'og_published_time': expense.date.isoformat(),
        'og_author_name': expense.user.username,
    }
    return render(request, 'expenses/expense_detail.html', {'expense': expense, 'meta': meta_context})

def statistics(request):
    expenses = Expense.objects.select_related('category', 'user').all()

    if not expenses.exists():
        return render(request,
                      'expenses/statistics.html',
                      {
                          'error_message': "Нет данных о расходах для анализа.",
                      }
                      )

    df = pd.DataFrame(list(expenses.values('amount', 'category__name', 'date')))
    df['amount'] = pd.to_numeric(df['amount'], errors='coerce')
    df['date'] = pd.to_datetime(df['date'], errors='coerce')
    df.set_index('date', inplace=True)

    df_monthly = df.resample('ME').sum()

    forecast = forecast_expenses()
    recommendation = generate_recommendations()

    category_sums = df.groupby('category__name')['amount'].sum()

    plt.figure(figsize=(12, 6))
    sns.barplot(x=category_sums.index, y=category_sums.values)
    plt.title('Исторические расходы по категориям')
    plt.xlabel('Категория')
    plt.ylabel('Сумма')
    img1 = BytesIO()  # Теперь работает!
    plt.savefig(img1, format='png')
    img1.seek(0)
    graph_url1 = base64.b64encode(img1.getvalue()).decode('utf8')
    plt.close()

    plt.figure(figsize=(8, 8))
    plt.pie(category_sums, labels=category_sums.index, autopct='%1.1f%%', startangle=90, colors=plt.cm.Paired.colors)
    plt.title('Распределение расходов по категориям')
    img2 = BytesIO()  # Теперь работает!
    plt.savefig(img2, format='png')
    img2.seek(0)
    graph_url2 = base64.b64encode(img2.getvalue()).decode('utf8')
    plt.close()

    graph_url3 = None
    if forecast:
        last_date = df_monthly.index.max()
        forecast_dates = pd.date_range(last_date, periods=len(forecast) + 1, freq='ME')[1:]
        forecast_df = pd.DataFrame({'date': forecast_dates, 'forecast': forecast})
        forecast_df.set_index('date', inplace=True)

        plt.figure(figsize=(12, 6))
        plt.plot(df_monthly.index, df_monthly['amount'], label='Исторические расходы', color='blue', marker='o')
        plt.plot(forecast_df.index, forecast_df['forecast'], label='Прогноз', linestyle='--', color='orange', marker='o')
        plt.title('Прогноз расходов на следующие месяцы')
        plt.xlabel('Дата')
        plt.ylabel('Сумма')
        plt.legend()
        img3 = BytesIO()  # Теперь работает!
        plt.savefig(img3, format='png')
        img3.seek(0)
        graph_url3 = base64.b64encode(img3.getvalue()).decode('utf8')
        plt.close()

    monthly_expenses = (
        Expense.objects.values('date__year', 'date__month')
        .annotate(total=Sum('amount'))
        .order_by('date__year', 'date__month')
    )

    monthly_labels = [f"{item['date__month']} {item['date__year']}" for item in monthly_expenses]
    monthly_data = [item['total'] for item in monthly_expenses]

    fig, ax = plt.subplots()
    ax.plot(monthly_labels, monthly_data, marker='o', color='tab:blue')
    ax.set_xlabel('Месяц')
    ax.set_ylabel('Сумма расходов (руб.)')
    ax.set_title('Динамика расходов по месяцам')
    ax.tick_params(axis='x', rotation=45)

    img1 = BytesIO()  # Теперь работает!
    plt.savefig(img1, format='png')
    img1.seek(0)
    graph_url4 = base64.b64encode(img1.getvalue()).decode('utf8')
    plt.close(fig)

    meta_context = {
        'title': 'Статистика расходов',
        'description': 'Анализ ваших расходов по категориям и прогноз.',
        'og_title': 'Статистика расходов',
        'og_description': f'Общая сумма: {category_sums.sum():.2f} руб.',
    }
    return render(request,
                  'expenses/statistics.html',
                  {
                      'graph_url1': graph_url1,
                      'graph_url2': graph_url2,
                      'graph_url3': graph_url3,
                      'graph_url4': graph_url4,
                      'forecast': forecast,
                      'recommendation': recommendation,
                      'meta': meta_context,  # NEW
                  }
                  )

@login_required
def transaction_history(request):
    cache_key = 'transactions_list'
    transactions = cache.get(cache_key)
    if not transactions:
        transactions = Expense.objects.select_related('category', 'user').all().order_by('-date')
        cache.set(cache_key, transactions, 60)

    paginator = Paginator(transactions, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    meta_context = {
        'title': 'История транзакций',
        'description': f'Ваши расходы: {transactions.count()} записей.',
        'og_title': 'История расходов',
        'og_description': 'Просмотр всех транзакций по датам.',
    }
    return render(request,
                  'expenses/transaction_history.html',
                  {
                      'transactions': page_obj,
                      'meta': meta_context,
                   }
                  )

def add_category(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('add_category')
    else:
        form = CategoryForm()

    categories = Category.objects.all()
    return render(request,
                  'expenses/add_category.html',
                  {
                      'form': form, 'categories': categories
                  }
                  )

def delete_category(request, category_id):
    category = get_object_or_404(Category, id=category_id)
    category.delete()
    return redirect('add_category')

def faq(request):
    return render(request,
                  'expenses/faq.html'
                  )

User = get_user_model()
def register_view(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')
    else:
        form = RegisterForm()
    return render(request,
                  'register.html',
                  {'form': form}
                  )

def login_view(request):
    if request.method == 'POST':
        form = LoginForm(data=request.POST)
        if form.is_valid():
            print(f"Form valid, cleaned: {form.cleaned_data}")
            user = form.get_user()
            print(f"Auth user: {user}")
            if user is not None:
                print("Logging in...")
                login(request, user, backend='django.contrib.auth.backends.ModelBackend')
                request.session.save()
                print(f"Session key after login: {request.session.session_key}")
                response = redirect('home')
                response.status_code = 302
                return response
            else:
                print("Auth failed")
                form.add_error(None, "Неверные учетные данные.")
        else:
            print(f"Form errors: {form.errors}")
    else:
        form = LoginForm()
    return render(request, 'login.html', {'form': form})

def logout_view(request):
    logout(request)
    return redirect('index')

@login_required
def family_account(request):
    family = request.user.family
    if request.method == 'POST':
        if 'create_family' in request.POST:
            form = FamilyForm(request.POST)
            if form.is_valid():
                family = form.save(commit=False)
                family.created_by = request.user
                family.save()
                request.user.family = family
                request.user.save()
                return redirect('family_account')
        elif 'add_member' in request.POST:
            form = AddMemberForm(request.POST)
            if form.is_valid():
                email = form.cleaned_data['email']
                try:
                    user = CustomUser.objects.get(email=email)
                    user.family = request.user.family
                    user.save()
                    return redirect('family_account')
                except CustomUser.DoesNotExist:
                    form.add_error('email', 'Пользователь с таким email не найден')
        elif 'remove_member' in request.POST:
            member_id = request.POST.get('member_id')
            try:
                member = CustomUser.objects.get(id=member_id, family=family)
                if member != request.user and member != family.created_by:
                    member.family = None
                    member.save()
            except CustomUser.DoesNotExist:
                pass
            return redirect('family_account')

    context = {
        'family_form': FamilyForm(),
        'add_member_form': AddMemberForm(),
        'family': request.user.family,
        'members': CustomUser.objects.filter(family=request.user.family) if request.user.family else None,
        'family_expenses': Expense.objects.select_related('category').filter(family=request.user.family).order_by('-date') if request.user.family else None,  # NEW: Prefetch
    }
    return render(request,
                  'expenses/family_account.html',
                  context
                  )

@login_required
def test_performance(request):
    cache_key = 'benchmark_data'
    data = cache.get(cache_key)
    if not data:
        data = [
            {'id': i, 'title': f'Тестовый расход #{i}', 'amount': 100 + i*10, 'date': f'2025-11-{i%30 +1:02d}', 'slug': f'test-{i}'}  # NEW: Slug
            for i in range(1, 51)
        ]

        plt.figure(figsize=(12, 6))
        amounts = [item['amount'] for item in data]
        plt.bar(range(len(amounts[:20])), amounts[:20])
        plt.title('Тестовый график расходов (LCP)')
        img_buffer = BytesIO()
        plt.savefig(img_buffer, format='png', dpi=100)  # Оптимизация
        img_buffer.seek(0)
        graph_url = base64.b64encode(img_buffer.getvalue()).decode('utf8')
        plt.close()
        data.append({'graph_url': graph_url})
        cache.set(cache_key, data, 120)

    meta_context = {'title': 'Тест производительности', 'description': 'SSR с 50 расходами и графиком.'}
    return render(request, 'expenses/performance_benchmark.html', {'data': data, 'meta': meta_context})