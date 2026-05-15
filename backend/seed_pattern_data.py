# ⛔ PRODUCTION SAFETY GUARD — DO NOT REMOVE
# This seeder injects SYNTHETIC data and must NOT run against a real database.
# The system is fully data-driven: all data must come from CSV uploads only.
import sys
print("⛔ seed_pattern_data.py is DISABLED. Use CSV upload to populate the system.")
sys.exit(0)

import sys
import os
from datetime import datetime, timedelta, date
import random
import numpy as np
from flask import Flask

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import config and database components directly
from config import Config
from database import db, User, Inventory, InventoryCategory, Sale, SaleItem, Forecast, InventoryMovement, Customer

def create_minimal_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)
    return app

def seed_pattern_data():
    app = create_minimal_app()
    with app.app_context():
        print("🚀 Starting Pattern-Rich Seeding (Minimal Context)...")
        
        # Clear specific tables
        try:
            db.session.query(SaleItem).delete()
            db.session.query(Sale).delete()
            db.session.query(InventoryMovement).delete()
            db.session.query(Forecast).delete()
            db.session.commit()
            print("   ✅ Cleared old sales data.")
        except Exception as e:
            db.session.rollback()
            print(f"   ⚠️ Error clearing data: {e}")
        
        # Ensure we have a user
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(username='admin', email='admin@demandiq.com', role='admin')
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
            
        customers = Customer.query.all()
        if not customers:
            c = Customer(name="Global Retail", email="contact@globalretail.com", phone="1234567890", address="Warehouse 1")
            db.session.add(c)
            db.session.commit()
            customers = [c]
            
        products = Inventory.query.all()
        if not products:
            print("❌ No products found. Please ensure the database is initialized with products first.")
            return

        # Pattern Constants
        BASE_SALES = 25
        TREND_SLOPE = 0.3
        WEEKEND_BOOST = 1.6
        SPIKE_INTERVAL = 15
        
        start_date = datetime.now() - timedelta(days=90)
        
        print(f"📊 Generating 90 days of history for {len(products)} products...")
        
        invoice_num = 20001
        for day_idx in range(91):
            current_date = start_date + timedelta(days=day_idx)
            is_weekend = current_date.weekday() >= 4 # Fri, Sat, Sun
            
            for product in products:
                # 1. Base + Trend
                val = BASE_SALES + (TREND_SLOPE * day_idx)
                
                # 2. Seasonality
                if is_weekend:
                    val *= WEEKEND_BOOST
                
                # 3. Periodic Spikes
                if day_idx > 0 and day_idx % SPIKE_INTERVAL == 0:
                    val *= random.uniform(2.5, 4.0)
                
                # 4. Noise (Gaussian)
                final_qty = int(np.random.normal(val, 2.0))
                final_qty = max(2, final_qty) # Ensure some sales
                
                # Create Sale
                sale = Sale(
                    invoice_number=f'INV-P-{invoice_num:06d}',
                    customer=random.choice(customers),
                    user=admin,
                    sale_date=current_date,
                    status='completed',
                    payment_method='upi',
                    subtotal=product.price * final_qty,
                    tax=product.price * final_qty * 0.18,
                    total=(product.price * final_qty) * 1.18
                )
                db.session.add(sale)
                
                item = SaleItem(
                    inventory=product,
                    quantity=final_qty,
                    unit_price=product.price,
                    discount=0,
                    total=product.price * final_qty,
                    sale=sale
                )
                db.session.add(item)
                
                invoice_num += 1
                
            if day_idx % 10 == 0:
                db.session.commit()
                print(f"   📅 Date: {current_date.strftime('%Y-%m-%d')} processed.")
        
        db.session.commit()
        print("✅ Seeding Complete! Predictable patterns established.")

if __name__ == "__main__":
    seed_pattern_data()
