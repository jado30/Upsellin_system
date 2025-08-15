import pandas as pd
from statsmodels.tsa.api import VAR
from recommendation.domain.models import UsageLog

def predict_user_usage_var(user):
    logs = UsageLog.objects.filter(user=user).values('month', 'call_used', 'internet_used', 'sms_used')

    if not logs:
        print(f"[VAR] No logs found for user {user.id}")
        return None

    df = pd.DataFrame(logs)
    df['month'] = pd.to_datetime(df['month'])
    df['Year'] = df['month'].dt.year
    df['Month'] = df['month'].dt.month

    monthly_df = df.groupby(['Year', 'Month']).agg({
        'call_used': 'sum',
        'internet_used': 'sum',
        'sms_used': 'sum'
    }).reset_index()

    monthly_df = monthly_df.rename(columns={
        'call_used': 'Total_Minutes_Used',
        'internet_used': 'Total_Data_Used',
        'sms_used': 'Total_SMS_Used'
    })

    monthly_df = monthly_df.sort_values(by=['Year', 'Month'])

    print(f"[VAR] User {user.id} → {len(monthly_df)} months of data")
    print(monthly_df)

    if len(monthly_df) < 3:
        print(f"[VAR] Skipped: Not enough months for user {user.id}")
        return None

    ts_data = monthly_df[['Total_Minutes_Used', 'Total_Data_Used', 'Total_SMS_Used']]
    train = ts_data.iloc[:-1]

    if train.shape[0] < 2:
        print(f"[VAR] Skipped: Only one row in train for user {user.id}")
        return None

    # التحقق من الثبات داخل train فقط
    if train.nunique().min() <= 1:
        print(f"[VAR] Skipped: constant columns in train for user {user.id}")
        return None

    try:
        print(train)
        max_lags = min(3, train.shape[0] - 1)
        model = VAR(train)
        model_fit = model.fit(maxlags=max_lags, trend='n')

        forecast = model_fit.forecast(train.values[-model_fit.k_ar:], steps=1)[0]

        return {
            'predicted_calls': max(forecast[0], 0),
            'predicted_data': max(forecast[1], 0),
            'predicted_sms': max(forecast[2], 0)
        }

    except Exception as e:
        print(f"[VAR] Error for user {user.id}: {e}")
        return None
