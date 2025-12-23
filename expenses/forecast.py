import pandas as pd
from statsmodels.tsa.arima.model import ARIMA
from .models import Expense


def forecast_expenses():
    expenses = Expense.objects.all()

    if not expenses.exists():
        print("Нет расходов в базе данных.")
        return []

    df = pd.DataFrame(list(expenses.values('date', 'amount')))

    df['date'] = pd.to_datetime(df['date'], errors='coerce')

    invalid_dates = df['date'].isnull().sum()
    if invalid_dates > 0:
        print(f"Удалено записей с некорректными датами: {invalid_dates}")
    df = df.dropna(subset=['date'])

    df.set_index('date', inplace=True)

    df['amount'] = pd.to_numeric(df['amount'], errors='coerce')
    df = df.dropna(subset=['amount'])

    if (df['amount'] < 0).any():
        print("Обнаружены отрицательные значения, они будут удалены.")
        df = df[df['amount'] >= 0]

    df_monthly = df.resample('ME').sum()

    if len(df_monthly) < 1:
        print("Недостаточно данных для прогноза.")
        return []

    if len(df_monthly) == 1:
        print("Мало данных. Используем копирование последнего значения.")
        return [df_monthly['amount'].iloc[-1]] * 3
    elif len(df_monthly) == 2:
        print("Мало данных. Используем линейную экстраполяцию.")
        growth = df_monthly['amount'].iloc[-1] - df_monthly['amount'].iloc[-2]
        return [df_monthly['amount'].iloc[-1] + growth * i for i in range(1, 4)]

    try:
        model = ARIMA(df_monthly['amount'], order=(5, 1, 0))
        model_fit = model.fit()
        forecast = model_fit.forecast(steps=3)

        print(f"Прогноз на следующие 3 месяца (ARIMA): {forecast}")

        return forecast.tolist()

    except Exception as arima_error:
        print(f"Ошибка при обучении модели ARIMA: {arima_error}")


