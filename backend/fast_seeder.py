import sys

# ⛔ PRODUCTION SAFETY GUARD — DO NOT REMOVE
# This seeder injects SYNTHETIC data and must NOT run against a real database.
# The system is fully data-driven: all data must come from CSV uploads only.
# To use this script for local dev only, comment out the two lines below.
print("⛔ fast_seeder.py is DISABLED. Use CSV upload to populate the system.")
sys.exit(0)

import sqlite3
import os
from datetime import datetime, timedelta
import random
import numpy as np

def fast_seed():
    db_paths = ['demandiq.db', 'instance/demandiq.db']
    db_file = None
    
    for path in db_paths:
        if os.path.exists(path):
            db_file = path
            break
            
    if not db_file:
        print("❌ Could not find demandiq.db in root or instance folder.")
        return

    print(f"🚀 Found database at: {db_file}")
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()

    def get_table_name(possible_names):
        for name in possible_names:
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (name,))
            if cursor.fetchone():
                return name
        return possible_names[0]

    def get_column_name(table, possible_names):
        cursor.execute(f"PRAGMA table_info({table})")
        columns = [c[1] for c in cursor.fetchall()]
        for name in possible_names:
            if name in columns:
                return name
        return possible_names[0]

    try:
        # Detect table names
        tbl_sale_items = get_table_name(['sale_items', 'sale_item'])
        tbl_sales = get_table_name(['sales', 'sale'])
        tbl_forecasts = get_table_name(['forecasts', 'forecast'])
        tbl_movements = get_table_name(['inventory_movements', 'inventory_movement'])
        tbl_customers = get_table_name(['customers', 'customer'])
        tbl_users = get_table_name(['users', 'user'])
        tbl_inventory = get_table_name(['inventory', 'inventories', 'product', 'products'])

        # Detect column names
        col_status = get_column_name(tbl_sales, ['payment_status', 'status'])

        # 1. Clear old data
        print("🗑️  Clearing old sales and forecasts...")
        cursor.execute(f"DELETE FROM {tbl_sale_items}")
        cursor.execute(f"DELETE FROM {tbl_sales}")
        cursor.execute(f"DELETE FROM {tbl_forecasts}")
        cursor.execute(f"DELETE FROM {tbl_movements}")
        
        # 2. Get products
        cursor.execute(f"SELECT id, product_name, price FROM {tbl_inventory}")
        products = cursor.fetchall()
        
        if not products:
            print("❌ No products found in database.")
            return

        # 3. Get customers and users
        cursor.execute(f"SELECT id FROM {tbl_customers} LIMIT 1")
        customer_row = cursor.fetchone()
        customer_id = customer_row[0] if customer_row else 1
        
        cursor.execute(f"SELECT id FROM {tbl_users} LIMIT 1")
        user_row = cursor.fetchone()
        user_id = user_row[0] if user_row else 1

        # 4. Pattern constants
        BASE_SALES = 25
        TREND_SLOPE = 0.3
        WEEKEND_BOOST = 1.6
        SPIKE_INTERVAL = 15
        
        start_date = datetime.now() - timedelta(days=90)
        
        print(f"📊 Seeding 90 days of history for {len(products)} products...")
        
        invoice_id = 900001
        for day_idx in range(91):
            curr_date = (start_date + timedelta(days=day_idx)).strftime('%Y-%m-%d %H:%M:%S')
            is_weekend = (start_date + timedelta(days=day_idx)).weekday() >= 4
            
            for prod_id, name, price in products:
                # Logic
                val = BASE_SALES + (TREND_SLOPE * day_idx)
                if is_weekend: val *= WEEKEND_BOOST
                if day_idx > 0 and day_idx % SPIKE_INTERVAL == 0: val *= 3.0
                
                qty = int(np.random.normal(val, 1.5))
                qty = max(2, qty)
                
                # Insert Sale
                invoice_num = f"INV-F-{invoice_id}"
                cursor.execute(f"""
                    INSERT INTO {tbl_sales} (invoice_number, customer_id, user_id, sale_date, {col_status}, payment_method, subtotal, tax, total, is_training_data)
                    VALUES (?, ?, ?, ?, 'completed', 'upi', ?, ?, ?, 1)
                """, (invoice_num, customer_id, user_id, curr_date, price*qty, price*qty*0.18, price*qty*1.18))
                
                sale_id = cursor.lastrowid
                
                # Insert Sale Item
                cursor.execute(f"""
                    INSERT INTO {tbl_sale_items} (sale_id, inventory_id, quantity, unit_price, discount, total, is_training_data)
                    VALUES (?, ?, ?, ?, 0, ?, 1)
                """, (sale_id, prod_id, qty, price, price*qty))
                
                invoice_id += 1
            
            if day_idx % 15 == 0:
                conn.commit()
                print(f"   📅 Progress: Day {day_idx}/90 done.")

        conn.commit()
        print("✅ Success! Pattern-rich data inserted via direct SQL.")
        
    except Exception as e:
        print(f"❌ Error during SQL seeding: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    fast_seed()
