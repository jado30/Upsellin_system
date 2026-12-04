import pandas as pd
import numpy as np
from xgboost import XGBRegressor
from recommendation.domain.models import UsageLog

def predict_user_usage_xgb(user, lags: int = 3):
    logs = UsageLog.objects.filter(user=user).order_by("month")

    if not logs.exists() or logs.count() < lags + 1:
        return None

    df = pd.DataFrame(list(logs.values(
        "month", "call_used", "internet_used", "sms_used"
    )))

    df["Year"] = 2024

    df.rename(columns={
        "month": "Month",
        "call_used": "Total_Minutes_Used",
        "internet_used": "Total_Data_Used",
        "sms_used": "Total_SMS_Used"
    }, inplace=True)

    numeric_cols = ["Year", "Month", "Total_Minutes_Used", "Total_Data_Used", "Total_SMS_Used"]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    test_row = df.iloc[-1]
    X_test = test_row[["Year", "Month"]].values.reshape(1, -1)

    train_df = df.iloc[:-1]
    X_train = train_df[["Year", "Month"]]
    y_minutes = train_df["Total_Minutes_Used"]
    y_data = train_df["Total_Data_Used"]
    y_sms = train_df["Total_SMS_Used"]

    model_minutes = XGBRegressor(n_estimators=50)
    model_minutes.fit(X_train, y_minutes)

    model_data = XGBRegressor(n_estimators=50)
    model_data.fit(X_train, y_data)

    model_sms = XGBRegressor(n_estimators=50)
    model_sms.fit(X_train, y_sms)

    # التنبؤ
    pred_minutes = float(model_minutes.predict(X_test)[0])
    pred_data = float(model_data.predict(X_test)[0])
    pred_sms = float(model_sms.predict(X_test)[0])

    return {
        "predicted_calls": pred_minutes,
        "predicted_data": pred_data,
        "predicted_sms": pred_sms
    }
