"""
Generate comprehensive sample data for DemandIQ
This creates realistic test data for all tables

⛔ DISABLED IN PRODUCTION — use CSV upload instead.
"""

# ⛔ PRODUCTION SAFETY GUARD — DO NOT REMOVE
import sys
print("⛔ generate_sample_data.py is DISABLED. Use CSV upload to populate the system.")
sys.exit(0)

import sys
import os
from datetime import datetime, timedelta, date
import random
import numpy as np

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app
from database import *

def generate_sample_data():
    """Generate all sample data with clear patterns for ML learning"""
    
    with app.app_context():
        print("\n" + "="*70)
        print("🎲 DemandIQ Pattern-Rich Sample Data Generator")
        print("="*70)
        
        # 1. Clear existing data
        print("\n🗑️  Clearing existing data...")
        db.session.query(SaleItem).delete()
        db.session.query(Sale).delete()
        db.session.query(InventoryMovement).delete()
        db.session.query(Inventory).delete()
        db.session.query(InventoryCategory).delete()
        db.session.query(Customer).delete()
        db.session.query(Forecast).delete()
        db.session.query(SocialMediaPost).delete()
        db.session.query(Alert).delete()
        db.session.query(User).delete()
        db.session.commit()
        print("   ✅ Cleared all existing data")
        
        # 1. Create Users
        print("\n1️⃣  Creating users...")
        users = []
        
        admin = User(username='admin', email='admin@demandiq.com', role='admin')
        admin.set_password('admin123')
        users.append(admin)
        
        manager = User(username='manager', email='manager@demandiq.com', role='manager')
        manager.set_password('manager123')
        users.append(manager)
        
        staff = User(username='staff', email='staff@demandiq.com', role='staff')
        staff.set_password('staff123')
        users.append(staff)
        
        for user in users:
            db.session.add(user)
        
        db.session.commit()
        print(f"   ✅ Created {len(users)} users (admin/admin123, manager/manager123, staff/staff123)")
        
        # 2. Create Categories
        print("\n2️⃣  Creating product categories...")
        categories_data = [
            {'name': 'Electronics', 'description': 'Electronic devices and accessories'},
            {'name': 'Audio', 'description': 'Speakers, headphones, earbuds'},
            {'name': 'Mobile Accessories', 'description': 'Cases, chargers, cables'},
            {'name': 'Computer Accessories', 'description': 'Keyboards, mice, stands'},
            {'name': 'Smart Devices', 'description': 'Smart watches, fitness trackers'}
        ]
        
        categories = []
        for cat_data in categories_data:
            category = InventoryCategory(**cat_data)
            db.session.add(category)
            categories.append(category)
        
        db.session.commit()
        print(f"   ✅ Created {len(categories)} categories")
        
        # 3. Create Inventory
        print("\n3️⃣  Creating inventory items...")
        products_data = [
            {
                'product_name': 'Wireless Earbuds Pro',
                'category': categories[1],
                'quantity': 150,
                'price': 79.99,
                'cost': 45.00,
                'min_threshold': 30,
                'max_threshold': 200,
                'supplier': 'AudioTech Inc',
                'description': 'Premium wireless earbuds with noise cancellation'
            },
            {
                'product_name': 'Smart Watch Elite',
                'category': categories[4],
                'quantity': 85,
                'price': 199.99,
                'cost': 120.00,
                'min_threshold': 20,
                'max_threshold': 100,
                'supplier': 'SmartTech Corp',
                'description': 'Advanced fitness tracking and notifications'
            },
            {
                'product_name': 'Portable Power Bank 20000mAh',
                'category': categories[2],
                'quantity': 200,
                'price': 29.99,
                'cost': 15.00,
                'min_threshold': 50,
                'max_threshold': 300,
                'supplier': 'PowerPlus Ltd',
                'description': 'Fast charging portable battery'
            },
            {
                'product_name': 'Premium Phone Case',
                'category': categories[2],
                'quantity': 300,
                'price': 19.99,
                'cost': 8.00,
                'min_threshold': 100,
                'max_threshold': 500,
                'supplier': 'CaseWorld',
                'description': 'Protective phone case with card holder'
            },
            {
                'product_name': 'Ergonomic Laptop Stand',
                'category': categories[3],
                'quantity': 120,
                'price': 49.99,
                'cost': 25.00,
                'min_threshold': 30,
                'max_threshold': 150,
                'supplier': 'OfficeMax',
                'description': 'Adjustable aluminum laptop stand'
            },
            {
                'product_name': 'USB-C Cable 2m',
                'category': categories[2],
                'quantity': 400,
                'price': 14.99,
                'cost': 5.00,
                'min_threshold': 150,
                'max_threshold': 600,
                'supplier': 'CablePro',
                'description': 'Durable braided USB-C cable'
            },
            {
                'product_name': 'Tempered Glass Screen Protector',
                'category': categories[2],
                'quantity': 350,
                'price': 12.99,
                'cost': 4.00,
                'min_threshold': 100,
                'max_threshold': 500,
                'supplier': 'ScreenGuard',
                'description': '9H hardness screen protection'
            },
            {
                'product_name': 'Bluetooth Speaker Mini',
                'category': categories[1],
                'quantity': 100,
                'price': 39.99,
                'cost': 20.00,
                'min_threshold': 25,
                'max_threshold': 150,
                'supplier': 'SoundWave Inc',
                'description': 'Portable waterproof speaker'
            },
            {
                'product_name': 'Wireless Gaming Mouse',
                'category': categories[3],
                'quantity': 90,
                'price': 59.99,
                'cost': 30.00,
                'min_threshold': 20,
                'max_threshold': 120,
                'supplier': 'GameTech',
                'description': 'RGB gaming mouse with 6 buttons'
            },
            {
                'product_name': 'Mechanical Keyboard RGB',
                'category': categories[3],
                'quantity': 65,
                'price': 89.99,
                'cost': 50.00,
                'min_threshold': 15,
                'max_threshold': 80,
                'supplier': 'GameTech',
                'description': 'Mechanical keyboard with RGB backlighting'
            },
            {
                'product_name': 'Webcam HD 1080p',
                'category': categories[3],
                'quantity': 75,
                'price': 69.99,
                'cost': 35.00,
                'min_threshold': 20,
                'max_threshold': 100,
                'supplier': 'VisionTech',
                'description': 'HD webcam with built-in microphone'
            },
            {
                'product_name': 'Phone Ring Holder',
                'category': categories[2],
                'quantity': 500,
                'price': 7.99,
                'cost': 2.00,
                'min_threshold': 200,
                'max_threshold': 800,
                'supplier': 'AccessoryHub',
                'description': '360° rotating phone ring stand'
            }
        ]
        
        inventory_items = []
        for idx, prod_data in enumerate(products_data):
            sku = f'SKU-{(idx+1):05d}'
            item = Inventory(
                sku=sku,
                product_name=prod_data['product_name'],
                category=prod_data['category'],
                quantity=prod_data['quantity'],
                price=prod_data['price'],
                cost=prod_data['cost'],
                min_threshold=prod_data['min_threshold'],
                max_threshold=prod_data['max_threshold'],
                supplier=prod_data['supplier'],
                description=prod_data['description'],
                location='Main Warehouse'
            )
            db.session.add(item)
            inventory_items.append(item)
            
            # Create initial stock movement
            movement = InventoryMovement(
                inventory=item,
                movement_type='in',
                quantity=item.quantity,
                previous_quantity=0,
                new_quantity=item.quantity,
                reason='Initial stock',
                user=admin
            )
            db.session.add(movement)
        
        db.session.commit()
        print(f"   ✅ Created {len(inventory_items)} inventory items")
        
        # 4. Create Customers
        print("\n4️⃣  Creating customers...")
        customers_data = [
            {'name': 'John Smith', 'email': 'john@email.com', 'phone': '555-0101', 'address': '123 Main St'},
            {'name': 'Sarah Johnson', 'email': 'sarah@email.com', 'phone': '555-0102', 'address': '456 Oak Ave'},
            {'name': 'Michael Brown', 'email': 'michael@email.com', 'phone': '555-0103', 'address': '789 Pine Rd'},
            {'name': 'Emily Davis', 'email': 'emily@email.com', 'phone': '555-0104', 'address': '321 Elm St'},
            {'name': 'David Wilson', 'email': 'david@email.com', 'phone': '555-0105', 'address': '654 Maple Dr'},
            {'name': 'Lisa Anderson', 'email': 'lisa@email.com', 'phone': '555-0106', 'address': '987 Cedar Ln'},
            {'name': 'James Taylor', 'email': 'james@email.com', 'phone': '555-0107', 'address': '147 Birch Way'},
            {'name': 'Jennifer Martinez', 'email': 'jennifer@email.com', 'phone': '555-0108', 'address': '258 Spruce Ct'}
        ]
        
        customers = []
        for cust_data in customers_data:
            customer = Customer(**cust_data)
            db.session.add(customer)
            customers.append(customer)
        
        db.session.commit()
        print(f"   ✅ Created {len(customers)} customers")
        
        # 5. Create Sales History (90 days)
        print("\n5️⃣  Creating sales history (90 days)...")
        end_date = datetime.now()
        start_date = end_date - timedelta(days=90)
        
        sales_count = 0
        invoice_num = 1
        
        current_date = start_date
        while current_date <= end_date:
            # 3-8 sales per day
            daily_sales = random.randint(3, 8)
            
            for _ in range(daily_sales):
                # Create sale
                sale = Sale(
                    invoice_number=f'INV-{current_date.strftime("%Y%m%d")}-{invoice_num:04d}',
                    customer=random.choice(customers) if random.random() > 0.3 else None,
                    user=random.choice(users),
                    sale_date=current_date + timedelta(hours=random.randint(9, 20)),
                    payment_method=random.choice(['cash', 'card', 'digital']),
                    payment_status='completed'
                )
                
                # Add 1-5 items to sale
                num_items = random.randint(1, 5)
                selected_products = random.sample(inventory_items, min(num_items, len(inventory_items)))
                
                subtotal = 0
                
                for product in selected_products:
                    quantity = random.randint(1, 3)
                    
                    # Skip if not enough stock
                    if product.quantity < quantity:
                        continue
                    
                    unit_price = product.price * random.uniform(0.95, 1.0)  # Slight price variation
                    discount = 0 if random.random() > 0.2 else random.uniform(2, 10)
                    item_total = (unit_price * quantity) - discount
                    
                    sale_item = SaleItem(
                        inventory=product,
                        quantity=quantity,
                        unit_price=unit_price,
                        discount=discount,
                        total=item_total
                    )
                    sale.items.append(sale_item)
                    
                    subtotal += item_total
                    
                    # Update inventory
                    old_qty = product.quantity
                    product.quantity -= quantity
                    
                    # Log movement
                    movement = InventoryMovement(
                        inventory=product,
                        movement_type='out',
                        quantity=quantity,
                        previous_quantity=old_qty,
                        new_quantity=product.quantity,
                        reason='Sale',
                        reference=sale.invoice_number,
                        user=sale.user
                    )
                    db.session.add(movement)
                
                if len(sale.items) > 0:
                    sale.subtotal = subtotal
                    sale.discount = 0
                    sale.tax = subtotal * 0.08  # 8% tax
                    sale.total = subtotal + sale.tax
                    
                    db.session.add(sale)
                    sales_count += 1
                    invoice_num += 1
            
            current_date += timedelta(days=1)
            
            # Commit every 10 days to avoid memory issues
            if (current_date - start_date).days % 10 == 0:
                db.session.commit()
                print(f"   📅 Generated sales up to {current_date.strftime('%Y-%m-%d')}...")
        
        db.session.commit()
        print(f"   ✅ Created {sales_count} sales transactions")
        
        # 6. Create Social Media Posts
        print("\n6️⃣  Creating social media posts...")
        platforms = ['Instagram', 'Reddit', 'Twitter']
        
        sample_posts = [
            "Just got these wireless earbuds and they're amazing! #tech #audio",
            "Love my new smart watch! Tracks everything perfectly 💪",
            "Great phone case, super protective and looks good",
            "The laptop stand improved my posture so much!",
            "Best power bank I've ever owned. Charges so fast!",
            "These earbuds have incredible sound quality",
            "Smart watch battery lasts for days. Highly recommend!",
            "This phone case survived a major drop. Worth it!",
            "USB-C cable is very durable. No fraying after months",
            "Screen protector saved my phone. Thank goodness!",
            "Bluetooth speaker is small but powerful",
            "Gaming mouse is so smooth and responsive",
            "Keyboard feels premium. Love the RGB lighting!",
            "Webcam quality is excellent for video calls",
            "Phone ring holder is super convenient",
            "Not impressed with the build quality",
            "Battery life could be better on this device",
            "A bit overpriced for what you get",
            "Instructions were unclear, hard to set up",
            "Works okay, nothing special really"
        ]
        
        posts_count = 0
        for i in range(300):  # 300 posts
            platform = random.choice(platforms)
            content = random.choice(sample_posts)
            
            # Determine sentiment
            negative_words = ['not', 'bad', 'poor', 'waste', 'disappointed', 'overpriced', 'unclear']
            positive_words = ['amazing', 'love', 'great', 'best', 'excellent', 'perfect', 'recommend']
            
            if any(word in content.lower() for word in negative_words):
                sentiment_score = random.uniform(-0.8, -0.2)
                sentiment_class = 'negative'
            elif any(word in content.lower() for word in positive_words):
                sentiment_score = random.uniform(0.3, 0.9)
                sentiment_class = 'positive'
            else:
                sentiment_score = random.uniform(-0.2, 0.3)
                sentiment_class = 'neutral'
            
            post_date = datetime.now() - timedelta(days=random.randint(0, 30))
            
            post = SocialMediaPost(
                platform=platform,
                post_id=f'{platform.lower()}-{i+1:06d}',
                content=content,
                author=f'user{random.randint(1000, 9999)}',
                sentiment_score=sentiment_score,
                sentiment_class=sentiment_class,
                engagement=random.randint(10, 1000),
                hashtags='tech,gadgets,electronics',
                post_date=post_date
            )
            db.session.add(post)
            posts_count += 1
        
        db.session.commit()
        print(f"   ✅ Created {posts_count} social media posts")
        
        # 7. Create Forecasts (30 days)
        print("\n7️⃣  Creating forecasts (30 days ahead)...")
        forecasts_count = 0
        
        for product in inventory_items[:5]:  # Forecast for top 5 products
            # Calculate average daily sales
            total_sold = db.session.query(db.func.sum(SaleItem.quantity)).join(Sale).filter(
                SaleItem.inventory_id == product.id,
                Sale.sale_date >= datetime.now() - timedelta(days=30)
            ).scalar() or 0
            
            avg_daily = total_sold / 30 if total_sold > 0 else random.uniform(2, 10)
            
            for i in range(1, 31):
                forecast_date = date.today() + timedelta(days=i)
                
                # Add trend and randomness
                trend = 1 + (0.02 * (i / 30))  # 2% growth trend
                seasonality = 1 + 0.1 * np.sin(i * 2 * np.pi / 7)  # Weekly pattern
                predicted = avg_daily * trend * seasonality * random.uniform(0.9, 1.1)
                
                forecast = Forecast(
                    inventory=product,
                    forecast_date=forecast_date,
                    predicted_quantity=predicted,
                    lower_bound=predicted * 0.85,
                    upper_bound=predicted * 1.15,
                    confidence=0.92,
                    model_version='sample_v2.0'
                )
                db.session.add(forecast)
                forecasts_count += 1
        
        db.session.commit()
        print(f"   ✅ Created {forecasts_count} forecasts")
        
        # 8. Create Alerts
        print("\n8️⃣  Creating alerts...")
        alerts_count = 0
        
        for product in inventory_items:
            if product.quantity <= product.min_threshold:
                alert = Alert(
                    alert_type='low_stock',
                    severity='high' if product.quantity == 0 else 'medium',
                    title=f'Low Stock: {product.product_name}',
                    message=f'Stock level ({product.quantity}) is below minimum threshold ({product.min_threshold}). Reorder recommended.'
                )
                db.session.add(alert)
                alerts_count += 1
            
            elif product.quantity >= product.max_threshold:
                alert = Alert(
                    alert_type='overstock',
                    severity='low',
                    title=f'Overstock: {product.product_name}',
                    message=f'Stock level ({product.quantity}) exceeds maximum threshold ({product.max_threshold}). Consider promotion.'
                )
                db.session.add(alert)
                alerts_count += 1
        
        db.session.commit()
        print(f"   ✅ Created {alerts_count} alerts")
        
        # Summary Statistics
        print("\n" + "="*70)
        print("📊 DATA GENERATION SUMMARY")
        print("="*70)
        
        print(f"\n👥 Users: {User.query.count()}")
        print(f"📦 Inventory Items: {Inventory.query.count()}")
        print(f"📂 Categories: {InventoryCategory.query.count()}")
        print(f"🛒 Sales Transactions: {Sale.query.count()}")
        print(f"📋 Sale Items: {SaleItem.query.count()}")
        print(f"👤 Customers: {Customer.query.count()}")
        print(f"📱 Social Media Posts: {SocialMediaPost.query.count()}")
        print(f"🔮 Forecasts: {Forecast.query.count()}")
        print(f"🔔 Alerts: {Alert.query.count()}")
        print(f"📊 Inventory Movements: {InventoryMovement.query.count()}")
        
        # Financial Summary
        total_revenue = db.session.query(db.func.sum(Sale.total)).scalar() or 0
        total_stock_value = db.session.query(
            db.func.sum(Inventory.quantity * Inventory.price)
        ).scalar() or 0
        
        print(f"\n💰 Total Revenue Generated: ${total_revenue:,.2f}")
        print(f"💵 Total Stock Value: ${total_stock_value:,.2f}")
        
        # Sample Products with Status
        print(f"\n📦 SAMPLE INVENTORY (First 5 items)")
        print("-" * 70)
        sample_items = Inventory.query.limit(5).all()
        for item in sample_items:
            status_emoji = "🔴" if item.get_status() == 'low' else "🟢" if item.get_status() == 'optimal' else "🟡"
            print(f"{status_emoji} {item.product_name:<30} Qty: {item.quantity:>4} | ${item.price:>7.2f} | {item.get_status().upper()}")
        
        print("\n" + "="*70)
        print("✅ SAMPLE DATA GENERATION COMPLETE!")
        print("="*70)
        print("\n🚀 You can now:")
        print("   1. Start backend: python app.py")
        print("   2. Login with: admin / admin123")
        print("   3. Explore all features!")
        print("\n💡 Database file: demandiq.db")
        print("="*70 + "\n")

if __name__ == '__main__':
    try:
        generate_sample_data()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()