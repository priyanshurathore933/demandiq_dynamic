"""
DemandIQ Accuracy Engine — forecast_engine.py
Centralized logic for data preprocessing, feature engineering, and XGBoost-hybrid modeling.
Target Accuracy: 60-75%+
"""
import math
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

try:
    from xgboost import XGBRegressor
    HAS_XGB = True
except ImportError:
    HAS_XGB = False

def preprocess_data(df):
    """
    Step 1: Data Preprocessing
    - Sort data by date
    - Convert date column to datetime
    - Remove outliers using IQR method
    - Fill missing values (ensure continuous time series)
    - Ensure no negative or invalid values
    """
    df = df.copy()
    if df.empty:
        return df

    # Convert to datetime and sort
    df['ds'] = pd.to_datetime(df['ds'])
    df = df.sort_values('ds').reset_index(drop=True)

    # Ensure continuous time series (Fill Missing Dates with 0)
    # This is critical for lag features and rolling stats
    all_dates = pd.date_range(start=df['ds'].min(), end=df['ds'].max(), freq='D')
    df = df.set_index('ds').reindex(all_dates).fillna(0).reset_index()
    df.rename(columns={'index': 'ds'}, inplace=True)

    # Remove outliers using IQR method
    Q1 = df['y'].quantile(0.25)
    Q3 = df['y'].quantile(0.75)
    IQR = Q3 - Q1
    lower_bound = Q1 - 1.5 * IQR
    upper_bound = Q3 + 1.5 * IQR
    
    # Cap outliers instead of removing to maintain time series continuity
    df['y'] = df['y'].clip(lower=0, upper=upper_bound)

    # Ensure no negative or invalid values
    df['y'] = df['y'].apply(lambda x: max(0, float(x)) if not math.isnan(x) else 0.0)

    return df

def create_features(df):
    """
    Step 2: Feature Engineering (MANDATORY)
    - lag_1, lag_2, lag_3
    - rolling_mean_7, rolling_std_7
    - day_of_week (0–6)
    - is_weekend (1 for Sat/Sun, else 0)
    - trend_index (sequential index)
    """
    df = df.copy()
    if len(df) == 0:
        return df

    # Lags (Previous day sales)
    for i in [1, 2, 3]:
        df[f'lag_{i}'] = df['y'].shift(i)

    # Rolling stats (7-day window) - use shift(1) to avoid data leakage
    df['rolling_mean_7'] = df['y'].shift(1).rolling(window=7, min_periods=1).mean()
    df['rolling_std_7'] = df['y'].shift(1).rolling(window=7, min_periods=1).std()

    # Time Features
    df['day_of_week'] = df['ds'].dt.dayofweek
    df['is_weekend'] = df['day_of_week'].apply(lambda x: 1 if x >= 5 else 0)

    # Trend Index
    df['trend_index'] = np.arange(len(df))

    # Fill NaNs created by shifting/rolling with conservative estimates
    df = df.fillna(0)
    
    return df

def train_xgboost_model(df):
    """
    Step 3: Model Upgrade
    - Use XGBoost as primary model:
    - n_estimators = 300, learning_rate = 0.05, max_depth = 5
    """
    if not HAS_XGB:
        return None

    # Exclude non-feature columns
    feature_cols = [
        'lag_1', 'lag_2', 'lag_3', 
        'rolling_mean_7', 'rolling_std_7', 
        'day_of_week', 'is_weekend', 
        'trend_index'
    ]
    
    # Ensure all features exist
    for col in feature_cols:
        if col not in df.columns:
            return None

    X = df[feature_cols]
    y = df['y']

    model = XGBRegressor(
        n_estimators=300,
        learning_rate=0.05,
        max_depth=5,
        random_state=42,
        objective='reg:squarederror'
    )
    
    model.fit(X, y)
    return model

def calculate_hybrid_prediction(xgb_pred, rolling_mean):
    """
    Ensemble smoothing:
    final_prediction = 0.7 * xgboost_prediction + 0.3 * rolling_mean
    """
    return (0.7 * max(0, xgb_pred)) + (0.3 * max(0, rolling_mean))

def get_metrics(actual, predicted):
    """
    Calculate: MAE, RMSE, MAPE
    Accuracy = 100 - MAPE
    """
    actual = np.array(actual)
    predicted = np.array(predicted)
    
    if len(actual) == 0:
        return {"mae": 0, "rmse": 0, "mape": 0, "accuracy": 0}

    mae = np.mean(np.abs(actual - predicted))
    rmse = math.sqrt(np.mean((actual - predicted)**2))
    
    # MAPE calculation (handle division by zero)
    # Using a small epsilon or filtering zeros as per standard practice
    mask = actual > 0
    if np.any(mask):
        mape = np.mean(np.abs((actual[mask] - predicted[mask]) / actual[mask])) * 100
    else:
        mape = 100.0 if np.any(predicted > 0) else 0.0

    # Accuracy = 100 - MAPE
    accuracy = 100 - mape
    accuracy = max(0.0, min(100.0, accuracy))

    return {
        "mae": round(float(mae), 4),
        "rmse": round(float(rmse), 4),
        "mape": round(float(mape), 2),
        "accuracy": round(float(accuracy), 2)
    }

def generate_future_forecast(df, days=30):
    """
    Step 6: Prediction — Generate future demand predictions.
    Requires at least 30 days of real CSV history.
    Returns a warning dict if data is insufficient — no synthetic fallbacks.
    """
    df = preprocess_data(df)

    # STRICT: Require at least 30 real data points — no MA or synthetic fallbacks
    if len(df) < 30:
        return {
            "warning": (
                f"Insufficient data: {len(df)} day(s) of history found. "
                "Forecast requires at least 30 days. Upload more sales history."
            ),
            "predictions": [],
            "data_points": len(df)
        }

    feat_df = create_features(df)

    if not HAS_XGB:
        return {
            "warning": "XGBoost is not installed. Install it with: pip install xgboost",
            "predictions": [],
            "data_points": len(df)
        }

    model = train_xgboost_model(feat_df)
    if model is None:
        return {
            "warning": "Model training failed on available data.",
            "predictions": [],
            "data_points": len(df)
        }

    future_predictions = []
    curr_df = feat_df.copy()
    last_date = curr_df['ds'].max()

    for i in range(1, days + 1):
        target_date = last_date + timedelta(days=i)

        row_idx = len(curr_df)
        new_row = {
            'ds': target_date,
            'trend_index': row_idx,
            'day_of_week': target_date.dayofweek,
            'is_weekend': 1 if target_date.dayofweek >= 5 else 0,
            'lag_1': curr_df['y'].iloc[-1],
            'lag_2': curr_df['y'].iloc[-2],
            'lag_3': curr_df['y'].iloc[-3],
            'rolling_mean_7': curr_df['y'].tail(7).mean(),
            'rolling_std_7': curr_df['y'].tail(7).std(ddof=0) if len(curr_df) >= 7 else 0.0,
        }

        feature_cols = [
            'lag_1', 'lag_2', 'lag_3',
            'rolling_mean_7', 'rolling_std_7',
            'day_of_week', 'is_weekend', 'trend_index'
        ]
        X_new = pd.DataFrame([new_row])[feature_cols]

        pred = float(model.predict(X_new)[0])
        # Hybrid smoothing: XGBoost 70% + rolling mean 30% for production stability
        pred = calculate_hybrid_prediction(pred, new_row['rolling_mean_7'])
        pred = max(0, pred)

        new_row['y'] = pred
        future_predictions.append({"date": target_date, "predicted": pred})

        # Append to curr_df so next iteration has correct lag values
        curr_df = pd.concat([curr_df, pd.DataFrame([new_row])], ignore_index=True)

    return future_predictions
