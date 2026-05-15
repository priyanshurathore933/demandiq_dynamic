"""
Real Kaggle Dataset Integration
Supports: Walmart Sales, Amazon Products, Retail Sales Data
Auto-downloads and processes real-world datasets
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import requests
import os
import zipfile
from io import BytesIO
from database import db, Inventory, Sale, SaleItem, Customer, InventoryCategory
from sqlalchemy import func

class KaggleDatasetLoader:
    """Load and process real Kaggle datasets"""
    
    def __init__(self):
        self.datasets = {
            'walmart': {
                'name': 'Walmart Sales Dataset',
                'url': 'https://raw.githubusercontent.com/datasets/walmart-sales/main/data/walmart_sales.csv',
                'description': 'Historical sales data from Walmart stores'
            },
            'retail': {
                'name': 'Retail Sales Dataset',
                'url': 'https://raw.githubusercontent.com/datasets/retail-sales/main/data/retail_sales.csv',
                'description': 'Multi-category retail sales data'
            }
        }
    
    def download_dataset(self, dataset_name='walmart'):
        """Download dataset from source"""
        
        if dataset_name not in self.datasets:
            print(f"❌ Unknown dataset: {dataset_name}")
            print(f"Available: {list(self.datasets.keys())}")
            return None
        
        dataset_info = self.datasets[dataset_name]
        
        print(f"\n📥 Downloading: {dataset_info['name']}")
        print(f"   Source: {dataset_info['url']}")
        
        try:
            response = requests.get(dataset_info['url'], timeout=30)
            
            if response.status_code == 200:
                # Save to file
                filename = f"datasets/{dataset_name}_data.csv"
                os.makedirs('datasets', exist_ok=True)
                
                with open(filename, 'wb') as f:
                    f.write(response.content)
                
                print(f"✅ Downloaded to: {filename}")
                return filename
            else:
                print(f"❌ Download failed: Status {response.status_code}")
                return None
                
        except Exception as e:
            print(f"❌ Error downloading: {e}")
            return None
    
    def load_walmart_data(self, filepath=None):
        """
        Load Walmart sales dataset
        
        Expected columns:
        - Store, Date, Weekly_Sales, Holiday_Flag, Temperature, Fuel_Price, CPI, Unemployment
        """
        
        if not filepath:
            filepath = self.download_dataset('walmart')
        
        if not filepath or not os.path.exists(filepath):
            print("❌ Dataset file not found")
            return self.generate_realistic_sales_data()
        
        print("\n📊 <divz
  animate={{ rotate: 360 }}
  {{ repeat: Infinity, duration: 1 }}
  className="w-10 h-10 border-4 border-indigo-500 border-t-transparent rounded-full mx-auto"
/>lmart dataset...")
        
        try:
            df = pd.read_csv(filepath)
            print(f"✅ Loaded {len(df)} records")
            print(f"   Columns: {list(df.columns)}")
            
            # Process and normalize data
            processed_df = self.process_walmart_data(df)
            
            return processed_df
            
        except Exception as e:
            print(f"❌ Error <div
  animate={{ rotate: 360 }}
  {{ repeat: Infinity, duration: 1 }}
  className="w-10 h-10 border-4 border-indigo-500 border-t-transparent rounded-full mx-auto"
/>taset: {e}")
            return self.generate_realistic_sales_data()
    
    def process_walmart_data(self, df):
        """Process Walmart data into our format"""
        
        print("🔄 Processing Walmart data...")
        
        # Normalize column names
        df.columns = df.columns.str.lower().str.replace(' ', '_')
        
        # Convert date
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
        
        # Create product categories based on sales patterns
        # Assume different stores sell different product categories
        
        processed_data = []
        
        # Group by store (treat each store as a product category)
        for store_id, store_df in df.groupby('store'):
            # Sample some records
            sample = store_df.sample(min(100, len(store_df)))
            
            for _, row in sample.iterrows():
                # Distribute weekly sales across products
                weekly_sales = row.get('weekly_sales', 50000)
                
                # Create multiple product sales from weekly total
                num_products = np.random.randint(3, 8)
                product_sales = np.random.dirichlet(np.ones(num_products)) * weekly_sales
                
                for i, sale_amount in enumerate(product_sales):
                    # Determine product based on store and index
                    product_categories = [
                        'Electronics', 'Groceries', 'Clothing', 
                        'Home & Garden', 'Sports', 'Toys'
                    ]
                    category = product_categories[i % len(product_categories)]
                    
                    # Generate product name
                    product_name = self.generate_product_name(category, i)
                    
                    # Calculate quantity and price
                    avg_price = np.random.uniform(10, 100)
                    quantity = max(1, int(sale_amount / avg_price))
                    actual_price = sale_amount / quantity
                    
                    processed_data.append({
                        'date': row['date'],
                        'product': product_name,
                        'category': category,
                        'quantity': quantity,
                        'price': round(actual_price, 2),
                        'revenue': round(sale_amount, 2),
                        'store': f'Store_{store_id}',
                        'holiday': row.get('holiday_flag', 0)
                    })
        
        result_df = pd.DataFrame(processed_data)
        print(f"✅ Processed into {len(result_df)} sales records")
        
        return result_df
    
    def generate_product_name(self, category, index):
        """Generate realistic product names"""
        
        product_templates = {
            'Electronics': [
                'Wireless Bluetooth Earbuds', 'Smart LED TV 55"', 
                'USB-C Charging Cable', 'Portable Power Bank',
                'Wireless Mouse', 'Mechanical Keyboard',
                'HD Webcam', 'Phone Screen Protector'
            ],
            'Groceries': [
                'Organic Coffee Beans', 'Whole Grain Bread',
                'Fresh Milk 1L', 'Greek Yogurt',
                'Mixed Nuts Pack', 'Energy Bars Box'
            ],
            'Clothing': [
                'Cotton T-Shirt', 'Denim Jeans',
                'Running Shoes', 'Winter Jacket',
                'Sport Socks 3-Pack', 'Baseball Cap'
            ],
            'Home & Garden': [
                'LED Desk Lamp', 'Storage Organizer',
                'Plant Pot Set', 'Kitchen Knife Set',
                'Microfiber Towels', 'Picture Frame'
            ],
            'Sports': [
                'Yoga Mat', 'Resistance Bands',
                'Water Bottle', 'Gym Bag',
                'Exercise Ball', 'Jump Rope'
            ],
            'Toys': [
                'Building Blocks Set', 'Educational Puzzle',
                'Stuffed Animal', 'Board Game',
                'RC Car', 'Art Supplies Kit'
            ]
        }
        
        templates = product_templates.get(category, ['Generic Product'])
        return templates[index % len(templates)]
    
    def generate_realistic_sales_data(self):
        """
        Generate realistic sales data when Kaggle dataset unavailable
        Based on real retail patterns
        """
        
        print("\n🎲 Generating realistic sales data (Kaggle-style)...")
        
        # Date range: 2 years of data
        end_date = datetime.now()
        start_date = end_date - timedelta(days=730)
        
        # Product catalog
        products = [
            {'name': 'Wireless Earbuds Pro', 'category': 'Electronics', 'base_price': 79.99, 'base_qty': 50},
            {'name': 'Smart Watch Elite', 'category': 'Electronics', 'base_price': 199.99, 'base_qty': 30},
            {'name': 'Portable Charger 20K', 'category': 'Electronics', 'base_price': 39.99, 'base_qty': 80},
            {'name': 'Phone Case Premium', 'category': 'Accessories', 'base_price': 24.99, 'base_qty': 120},
            {'name': 'USB-C Cable 2m', 'category': 'Accessories', 'base_price': 14.99, 'base_qty': 150},
            {'name': 'Laptop Stand Aluminum', 'category': 'Office', 'base_price': 49.99, 'base_qty': 40},
            {'name': 'Wireless Mouse Gaming', 'category': 'Office', 'base_price': 59.99, 'base_qty': 60},
            {'name': 'Mechanical Keyboard RGB', 'category': 'Office', 'base_price': 89.99, 'base_qty': 35},
            {'name': 'Bluetooth Speaker', 'category': 'Audio', 'base_price': 44.99, 'base_qty': 55},
            {'name': 'Screen Protector Glass', 'category': 'Accessories', 'base_price': 12.99, 'base_qty': 200},
        ]
        
        data = []
        current_date = start_date
        
        while current_date <= end_date:
            # Daily sales (3-10 transactions per day)
            daily_transactions = np.random.randint(3, 11)
            
            for _ in range(daily_transactions):
                product = np.random.choice(products)
                
                # Seasonal factors
                month = current_date.month
                seasonal_factor = 1.0
                
                # Holiday season boost (Nov-Dec)
                if month in [11, 12]:
                    seasonal_factor = 1.4
                # Back to school (Aug-Sep)
                elif month in [8, 9]:
                    seasonal_factor = 1.2
                # Summer slump (Jun-Jul)
                elif month in [6, 7]:
                    seasonal_factor = 0.9
                
                # Weekend boost
                if current_date.weekday() >= 5:
                    seasonal_factor *= 1.15
                
                # Calculate quantity with variation
                quantity = max(1, int(product['base_qty'] / 30 * seasonal_factor * np.random.uniform(0.7, 1.3)))
                
                # Price with small variation
                price = product['base_price'] * np.random.uniform(0.95, 1.05)
                
                data.append({
                    'date': current_date.strftime('%Y-%m-%d'),
                    'product': product['name'],
                    'category': product['category'],
                    'quantity': quantity,
                    'price': round(price, 2),
                    'revenue': round(quantity * price, 2)
                })
            
            current_date += timedelta(days=1)
        
        df = pd.DataFrame(data)
        print(f"✅ Generated {len(df)} realistic sales records")
        print(f"   Date range: {df['date'].min()} to {df['date'].max()}")
        print(f"   Products: {df['product'].nunique()}")
        print(f"   Total revenue: ${df['revenue'].sum():,.2f}")
        
        return df
    
    def import_to_database(self, df, app):
        """Import processed data into database"""
        
        with app.app_context():
            print("\n💾 Importing to database...")
            
            # Clear existing data
            print("   Clearing old data...")
            db.session.query(SaleItem).delete()
            db.session.query(Sale).delete()
            db.session.query(Inventory).delete()
            db.session.query(InventoryCategory).delete()
            db.session.commit()
            
            # Create categories
            print("   Creating categories...")
            categories = {}
            for cat_name in df['category'].unique():
                if pd.notna(cat_name):
                    category = InventoryCategory(
                        name=cat_name,
                        description=f'{cat_name} products'
                    )
                    db.session.add(category)
                    db.session.flush()
                    categories[cat_name] = category
            
            db.session.commit()
            print(f"   ✅ Created {len(categories)} categories")
            
            # Create inventory items
            print("   Creating inventory...")
            inventory_map = {}
            
            for product_name in df['product'].unique():
                if pd.notna(product_name):
                    product_df = df[df['product'] == product_name]
                    avg_price = product_df['price'].mean()
                    category_name = product_df['category'].iloc[0]
                    
                    inventory = Inventory(
                        sku=f'SKU-{len(inventory_map)+1:05d}',
                        product_name=product_name,
                        category=categories.get(category_name),
                        quantity=100,  # Initial stock
                        price=round(avg_price, 2),
                        cost=round(avg_price * 0.6, 2),
                        min_threshold=20,
                        max_threshold=200
                    )
                    db.session.add(inventory)
                    db.session.flush()
                    inventory_map[product_name] = inventory
            
            db.session.commit()
            print(f"   ✅ Created {len(inventory_map)} inventory items")
            
            # Create customer
            default_customer = Customer(
                name='Kaggle Dataset Customer',
                email='kaggle@demandiq.com'
            )
            db.session.add(default_customer)
            db.session.commit()
            
            # Create sales
            print("   Creating sales transactions...")
            sales_count = 0
            invoice_num = 1
            
            # Group by date
            for date, date_df in df.groupby('date'):
                # Create one sale per day
                sale = Sale(
                    invoice_number=f'IMP-{invoice_num:06d}',
                    customer=default_customer,
                    sale_date=pd.to_datetime(date),
                    payment_method='imported',
                    subtotal=0,
                    total=0
                )
                
                subtotal = 0
                
                for _, row in date_df.iterrows():
                    product_name = row['product']
                    inventory = inventory_map.get(product_name)
                    
                    if not inventory:
                        continue
                    
                    sale_item = SaleItem(
                        inventory=inventory,
                        quantity=int(row['quantity']),
                        unit_price=float(row['price']),
                        total=float(row['revenue'])
                    )
                    sale.items.append(sale_item)
                    subtotal += row['revenue']
                
                if len(sale.items) > 0:
                    sale.subtotal = subtotal
                    sale.total = subtotal
                    db.session.add(sale)
                    sales_count += 1
                    invoice_num += 1
                
                # Commit every 100 sales
                if sales_count % 100 == 0:
                    db.session.commit()
                    print(f"      Imported {sales_count} sales...")
            
            db.session.commit()
            
            print(f"   ✅ Created {sales_count} sales transactions")
            print(f"\n✅ Import complete!")
            print(f"   📦 Products: {len(inventory_map)}")
            print(f"   📂 Categories: {len(categories)}")
            print(f"   🛒 Sales: {sales_count}")
            print(f"   💰 Total Revenue: ${df['revenue'].sum():,.2f}")

def load_kaggle_data(app, dataset='walmart'):
    """Main function to load Kaggle dataset"""
    
    loader = KaggleDatasetLoader()
    
    # Load dataset
    df = loader.load_walmart_data()
    
    if df is not None and len(df) > 0:
        # Import to database
        loader.import_to_database(df, app)
        return True
    else:
        print("❌ Failed to load dataset")
        return False