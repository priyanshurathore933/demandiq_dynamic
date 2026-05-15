
import os
import sys
import pandas as pd
from datetime import datetime

# Add the current directory to sys.path
sys.path.append(os.getcwd())

from app import app, db, Inventory, Sale, SaleItem
from models.validation_engine import validate_product_prediction, validate_all_products

def verify():
    with app.app_context():
        print("--- DemandIQ Accuracy Verification ---")
        
        # 1. Get products with enough data
        from sqlalchemy import func
        rows = (
            db.session.query(
                Inventory.id,
                Inventory.product_name,
                func.count(func.distinct(func.date(Sale.sale_date))).label("sale_days"),
            )
            .join(SaleItem, SaleItem.inventory_id == Inventory.id)
            .join(Sale, Sale.id == SaleItem.sale_id)
            .filter(Inventory.is_active == True)
            .group_by(Inventory.id, Inventory.product_name)
            .having(func.count(func.distinct(func.date(Sale.sale_date))) >= 1) # Check any for now
            .order_by(func.count(func.distinct(func.date(Sale.sale_date))).desc())
            .limit(1)
            .all()
        )
        
        if not rows:
            print("No sales data found in DB.")
            return

        print(f"Found {len(rows)} products with sales data.")
        
        for r in rows:
            print(f"\nValidating Product: {r.product_name} (ID: {r.id}, Days: {r.sale_days})")
            res = validate_product_prediction(r.id, db, Sale, SaleItem, Inventory)
            
            if res.get('success'):
                metrics = res['metrics']
                print(f"  Model Used: {res['model_used']}")
                print(f"  Accuracy:   {metrics['accuracy']}%")
                print(f"  MAPE:       {metrics['mape']}%")
                print(f"  MAE:        {metrics['mae']}")
                print(f"  Data Pts:   {res['data_points']}")
                print(f"  Split:      {res['train_size']} train / {res['test_size']} test")
            else:
                print(f"  Validation failed: {res.get('error')}")

if __name__ == "__main__":
    verify()
