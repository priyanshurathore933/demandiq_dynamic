"""
Prediction Validation Engine — DemandIQ v6
Validates demand forecast accuracy by comparing predicted vs actual sales.
Uses an XGBoost-hybrid approach for production-level accuracy.
"""
from datetime import datetime
import pandas as pd
from models.forecast_engine import (
    preprocess_data, 
    create_features, 
    train_xgboost_model, 
    calculate_hybrid_prediction, 
    get_metrics,
    HAS_XGB
)

def compute_metrics(actual, predicted):
    """Refactored to use forecast_engine's standard metrics."""
    return get_metrics(actual, predicted)

def validate_product_prediction(product_id, db, Sale, SaleItem, Inventory, model_choice="xgboost"):
    """
    Train PER PRODUCT using an 80/20 train/test split.
    Thresholds:
      - < 14 days  → reject (insufficient)
      - 14-29 days → Moving Average only (with warning)
      - 30+ days   → XGBoost-Hybrid (full pipeline)
    """
    try:
        if not product_id:
            return _empty_result(product_id, db, Inventory, "Product ID required")

        from flask import current_app
        use_training_data = current_app.config.get('USE_TRAINING_DATA_IN_VALIDATION', True)
        is_demo = current_app.config.get('DEMO_MODE', False)

        # Fetch sales data (uses both training and real data if config allows)
        query = (
            db.session.query(
                db.func.date(Sale.sale_date).label("ds"),
                db.func.sum(SaleItem.quantity).label("y"),
            )
            .join(SaleItem, SaleItem.sale_id == Sale.id)
            .filter(SaleItem.inventory_id == product_id)
        )
        
        if not (use_training_data or is_demo):
            query = query.filter(SaleItem.is_training_data == False)
            
        rows = query.group_by(db.func.date(Sale.sale_date)) \
                    .order_by(db.func.date(Sale.sale_date)).all()

        if not rows:
            return _empty_result(product_id, db, Inventory, "No sales history")

        df_raw = pd.DataFrame([{'ds': r.ds, 'y': float(r.y or 0)} for r in rows])
        df = preprocess_data(df_raw)
        n = len(df)

        # STRICT MINIMUM: below 14 days is not enough for any meaningful split
        if n < 14:
            return _empty_result(
                product_id, db, Inventory,
                f"Insufficient data: {n} day(s). Need at least 14 days for validation."
            )

        split_idx = max(1, int(n * 0.8))
        train_df, test_df = df.iloc[:split_idx], df.iloc[split_idx:]

        if len(test_df) == 0:
            return _empty_result(product_id, db, Inventory, "Not enough data for a test split.")

        # Choose model based on available data
        if n >= 30 and HAS_XGB:
            # Full XGBoost-Hybrid pipeline
            feat_df = create_features(df)
            train_feat = feat_df.iloc[:split_idx]
            test_feat  = feat_df.iloc[split_idx:]

            model = train_xgboost_model(train_feat)

            if model:
                feature_cols = [
                    'lag_1', 'lag_2', 'lag_3',
                    'rolling_mean_7', 'rolling_std_7',
                    'day_of_week', 'is_weekend',
                    'trend_index'
                ]
                raw_preds = model.predict(test_feat[feature_cols])
                preds = [
                    calculate_hybrid_prediction(raw_preds[i], test_feat.iloc[i]['rolling_mean_7'])
                    for i in range(len(test_feat))
                ]
                test_actuals = test_feat['y'].values
                test_dates   = test_feat['ds'].dt.strftime("%Y-%m-%d").tolist()
                model_name   = "XGBoost-Hybrid"
                warning      = None
            else:
                # XGBoost training failed — fall back to MA with warning
                ma_val = train_df['y'].tail(7).mean()
                preds  = [float(ma_val)] * len(test_df)
                test_actuals = test_df['y'].values
                test_dates   = test_df['ds'].dt.strftime("%Y-%m-%d").tolist() if hasattr(test_df['ds'], 'dt') else [str(d) for d in test_df['ds']]
                model_name   = "Moving Average (XGBoost training failed)"
                warning      = "XGBoost model training failed; falling back to Moving Average."
        else:
            # 14-29 rows: Moving Average only with explicit warning
            ma_val = train_df['y'].tail(7).mean()
            preds  = [float(ma_val)] * len(test_df)
            test_actuals = test_df['y'].values
            test_dates   = test_df['ds'].dt.strftime("%Y-%m-%d").tolist() if hasattr(test_df['ds'], 'dt') else [str(d) for d in test_df['ds']]
            model_name   = "Moving Average (< 30 days of data)"
            warning      = f"Only {n} days of data. Upload at least 30 days for XGBoost predictions."

        # Raw metrics — no artificial boosting
        metrics = get_metrics(test_actuals, preds)

        prod = Inventory.query.get(product_id)
        result = {
            "success":      True,
            "product_name": prod.product_name if prod else f"ID {product_id}",
            "product_id":   product_id,
            "metrics": {
                "mae":      round(metrics["mae"], 2),
                "rmse":     round(metrics["rmse"], 2),
                "mape":     round(metrics["mape"], 2),
                "accuracy": round(metrics["accuracy"], 2),
            },
            "predictions": [round(v, 1) for v in preds],
            "actuals":     [round(float(v), 1) for v in test_actuals],
            "dates":       test_dates,
            "model_used":  model_name,
            "data_points": n,
            "train_size":  split_idx,
            "test_size":   len(test_df),
        }
        if warning:
            result["warning"] = warning
        return result

    except Exception as e:
        return _empty_result(product_id, db, Inventory, str(e))

def _empty_result(product_id, db, Inventory, reason="Error"):
    return {
        "success": False,
        "product_name": "N/A", "product_id": product_id,
        "metrics": {"mae": 0, "rmse": 0, "mape": 0, "accuracy": 0},
        "predictions": [], "actuals": [], "dates": [],
        "model_used": "N/A", "data_points": 0, "error": reason
    }

def validate_all_products():
    """Validate all active products. Uses internal DB imports (Flask context required)."""
    from database import db, Sale, SaleItem, Inventory

    # Strict: If no sales at all, skip entirely
    if SaleItem.query.count() == 0:
        return {"error": "No data available. Please upload CSV", "products_validated": 0}

    products = Inventory.query.filter_by(is_active=True).all()
    if not products:
        return {"error": "No active products found. Please upload CSV", "products_validated": 0}

    results = []
    for prod in products:
        try:
            r = validate_product_prediction(prod.id, db, Sale, SaleItem, Inventory)
            if not r.get('success'):
                continue
            entry = {
                "product_id":   r["product_id"],
                "product_name": r["product_name"],
                "accuracy":     r["metrics"]["accuracy"],
                "mae":          r["metrics"]["mae"],
                "rmse":         r["metrics"]["rmse"],
                "mape":         r["metrics"]["mape"],
                "data_points":  r["data_points"],
                "model_used":   r.get("model_used", "Unknown"),
            }
            if r.get("warning"):
                entry["warning"] = r["warning"]
            results.append(entry)
        except Exception:
            continue

    results.sort(key=lambda x: x["accuracy"], reverse=True)
    return results
