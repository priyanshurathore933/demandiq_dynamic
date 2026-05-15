from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename
import os, io, csv, math
from datetime import datetime, timedelta, date
import numpy as np
import pandas as pd
import json

try:
    from xgboost import XGBRegressor
    HAS_XGB = True
except ImportError:
    HAS_XGB = False

from models.forecast_engine import (
    preprocess_data, 
    create_features, 
    train_xgboost_model, 
    calculate_hybrid_prediction,
    HAS_XGB as HAS_ML_ENGINE
)

from models.validation_engine import (
        validate_product_prediction,
        validate_all_products,
    )

from data_collectors.social_media_engine import social_engine, start_social_collection
from config import Config
from database import (db, User, Inventory, InventoryCategory, InventoryMovement,
                      Customer, Sale, SaleItem, Forecast, SocialMediaPost, init_db)
app = Flask(__name__)
app.config.from_object(Config)
CORS(app, resources={r"/api/*": {"origins": "*"}}, supports_credentials=True)
jwt = JWTManager(app)
init_db(app)
with app.app_context():
    # Strict requirement: "Clear old data on start"
    # If no sales exist, wipe all inventory and forecasts to ensure empty state.
    try:
        if SaleItem.query.count() == 0:
            db.session.query(Forecast).delete()
            db.session.query(InventoryMovement).delete()
            db.session.query(Inventory).delete()
            db.session.query(InventoryCategory).delete()
            db.session.query(Customer).delete()
            db.session.commit()
            print("🧹 Empty state enforced: No sales records found, cleaned phantom products.")
    except Exception as e:
        print(f"⚠️ Startup cleanup skipped: {e}")

os.makedirs(app.config.get('UPLOAD_FOLDER', 'uploads'), exist_ok=True)

ALLOWED_EXTENSIONS = {'csv', 'xlsx', 'xls'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def generate_sku():
    import random, string
    while True:
        sku = 'SKU-' + ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        if not Inventory.query.filter_by(sku=sku).first():
            return sku


def generate_invoice_number():
    today = datetime.now().strftime('%Y%m%d')
    last = Sale.query.filter(Sale.invoice_number.like(f'INV-{today}%')).order_by(Sale.id.desc()).first()
    num = (int(last.invoice_number.split('-')[-1]) + 1) if last else 1
    return f'INV-{today}-{num:04d}'


# ==================== AUTH ====================

@app.route('/api/auth/register', methods=['POST'])
def register():
    try:
        data = request.json
        if not all(k in data for k in ['username', 'email', 'password']):
            return jsonify({'error': 'Missing required fields'}), 400
        if User.query.filter_by(username=data['username']).first():
            return jsonify({'error': 'Username already exists'}), 400
        if User.query.filter_by(email=data['email']).first():
            return jsonify({'error': 'Email already exists'}), 400
        user = User(username=data['username'], email=data['email'], role=data.get('role', 'staff'))
        user.set_password(data['password'])
        db.session.add(user); db.session.commit()
        return jsonify({'message': 'Registered successfully', 'user': user.to_dict()}), 201
    except Exception as e:
        db.session.rollback(); return jsonify({'error': str(e)}), 500


@app.route('/api/auth/login', methods=['POST'])
def login():
    try:
        data = request.json
        if not data.get('username') or not data.get('password'):
            return jsonify({'error': 'Username and password required'}), 400
        user = User.query.filter_by(username=data['username']).first()
        if not user or not user.check_password(data['password']):
            return jsonify({'error': 'Invalid credentials'}), 401
        if not user.is_active:
            return jsonify({'error': 'Account disabled'}), 403
        user.last_login = datetime.utcnow(); db.session.commit()
        return jsonify({'access_token': create_access_token(identity=user.id),
                        'user': user.to_dict()})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/auth/me', methods=['GET'])
@jwt_required()
def get_current_user_info():
    try:
        user = User.query.get(get_jwt_identity())
        return jsonify(user.to_dict()) if user else (jsonify({'error': 'Not found'}), 404)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# GLOBAL DATA FLAG - Single Source of Truth
HAS_USER_DATA = False

def has_real_data():
    global HAS_USER_DATA
    return HAS_USER_DATA

def has_user_data():
    global HAS_USER_DATA
    return HAS_USER_DATA

# ==================== SYSTEM ====================

@app.route('/api/reset-data', methods=['POST'])
def reset_all_data():
    """Wipe all user-uploaded data to start fresh."""
    try:
        from database import Sale, SaleItem, Inventory, InventoryMovement, Forecast, Customer
        db.session.query(SaleItem).delete()
        db.session.query(Sale).delete()
        db.session.query(Forecast).delete()
        db.session.query(InventoryMovement).delete()
        db.session.query(Inventory).delete()
        db.session.query(Customer).delete()
        db.session.commit()
        return jsonify({'message': 'System reset successfully. All data wiped.'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# ==================== INVENTORY ====================

@app.route('/api/inventory/items', methods=['GET'])
def get_inventory_items():
    try:
        global HAS_USER_DATA
        if not HAS_USER_DATA:
            return jsonify({
                "message": "No data available. Please upload CSV",
                "data": [],
                "todayRevenue": 0,
                "monthlyRevenue": 0,
                "totalRevenue": 0,
                "inventoryValue": 0,
                "products": []
            })
            
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 50, type=int)
        search = request.args.get('search', '')
        category = request.args.get('category', '')
        status = request.args.get('status', '')
        query = Inventory.query
        if search:
            query = query.filter((Inventory.product_name.ilike(f'%{search}%')) |
                                 (Inventory.sku.ilike(f'%{search}%')))
        if category:
            query = query.join(InventoryCategory).filter(InventoryCategory.name == category)
        if status == 'low':
            query = query.filter(Inventory.quantity <= Inventory.min_threshold)
        elif status == 'overstock':
            query = query.filter(Inventory.quantity >= Inventory.max_threshold)
        pagination = query.order_by(Inventory.product_name).paginate(
            page=page, per_page=per_page, error_out=False)
        return jsonify({'items': [i.to_dict() for i in pagination.items],
                        'total': pagination.total, 'pages': pagination.pages, 'current_page': page})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/inventory/item/<int:item_id>', methods=['GET'])
def get_inventory_item(item_id):
    try:
        item = Inventory.query.get(item_id)
        return jsonify(item.to_dict()) if item else (jsonify({'error': 'Not found'}), 404)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/inventory/add', methods=['POST'])
def add_inventory_item():
    try:
        data = request.json
        if not data.get('product_name') or not data.get('price'):
            return jsonify({'error': 'Product name and price required'}), 400
        sku = data.get('sku') or generate_sku()
        if data.get('sku') and Inventory.query.filter_by(sku=sku).first():
            return jsonify({'error': 'SKU exists'}), 400
        item = Inventory(sku=sku, product_name=data['product_name'],
            quantity=int(data.get('quantity', 0)), price=float(data['price']),
            cost=float(data.get('cost', 0)), min_threshold=int(data.get('min_threshold', 10)),
            max_threshold=int(data.get('max_threshold', 1000)),
            description=data.get('description', ''), supplier=data.get('supplier', ''),
            location=data.get('location', 'Main Warehouse'))
        if data.get('category'):
            cat = InventoryCategory.query.filter_by(name=data['category']).first()
            if not cat: cat = InventoryCategory(name=data['category']); db.session.add(cat)
            item.category = cat
        db.session.add(item); db.session.commit()
        db.session.add(InventoryMovement(inventory_id=item.id, movement_type='in',
            quantity=item.quantity, previous_quantity=0, new_quantity=item.quantity,
            reason='Initial stock'))
        db.session.commit()
        return jsonify({'message': 'Item added', 'item': item.to_dict()}), 201
    except Exception as e:
        db.session.rollback(); return jsonify({'error': str(e)}), 500


@app.route('/api/inventory/update/<int:item_id>', methods=['PUT'])
def update_inventory_item(item_id):
    try:
        item = Inventory.query.get(item_id)
        if not item: return jsonify({'error': 'Not found'}), 404
        data = request.json; old_qty = item.quantity
        for f in ['product_name', 'description', 'supplier', 'location']:
            if f in data: setattr(item, f, data[f])
        for f in ['min_threshold', 'max_threshold']:
            if f in data: setattr(item, f, int(data[f]))
        for f in ['price', 'cost']:
            if f in data: setattr(item, f, float(data[f]))
        if 'quantity' in data: item.quantity = int(data['quantity'])
        if 'is_active' in data: item.is_active = data['is_active']
        if 'category' in data:
            cat = InventoryCategory.query.filter_by(name=data['category']).first()
            if not cat: cat = InventoryCategory(name=data['category']); db.session.add(cat)
            item.category = cat
        item.updated_at = datetime.utcnow()
        if old_qty != item.quantity:
            db.session.add(InventoryMovement(inventory_id=item.id, movement_type='adjustment',
                quantity=abs(item.quantity - old_qty), previous_quantity=old_qty,
                new_quantity=item.quantity, reason=data.get('reason', 'Manual adjustment')))
        db.session.commit()
        return jsonify({'message': 'Updated', 'item': item.to_dict()})
    except Exception as e:
        db.session.rollback(); return jsonify({'error': str(e)}), 500


@app.route('/api/inventory/delete/<int:item_id>', methods=['DELETE'])
def delete_inventory_item(item_id):
    try:
        item = Inventory.query.get(item_id)
        if not item: return jsonify({'error': 'Not found'}), 404
        item.is_active = False; db.session.commit()
        return jsonify({'message': 'Deleted'})
    except Exception as e:
        db.session.rollback(); return jsonify({'error': str(e)}), 500


@app.route('/api/inventory/bulk-add', methods=['POST'])
def bulk_add_inventory():
    try:
        items_data = request.json.get('items', [])
        if not items_data: return jsonify({'error': 'No items'}), 400
        added, errors = [], []
        for idx, d in enumerate(items_data):
            try:
                sku = d.get('sku', generate_sku())
                if Inventory.query.filter_by(sku=sku).first():
                    errors.append(f"Row {idx+1}: SKU {sku} exists"); continue
                item = Inventory(sku=sku, product_name=d['product_name'],
                    quantity=int(d.get('quantity', 0)), price=float(d['price']),
                    cost=float(d.get('cost', 0)), min_threshold=int(d.get('min_threshold', 10)),
                    max_threshold=int(d.get('max_threshold', 1000)),
                    description=d.get('description', ''), supplier=d.get('supplier', ''),
                    location=d.get('location', 'Main Warehouse'))
                if d.get('category'):
                    cat = InventoryCategory.query.filter_by(name=d['category']).first()
                    if not cat: cat = InventoryCategory(name=d['category']); db.session.add(cat)
                    item.category = cat
                db.session.add(item); db.session.flush()
                db.session.add(InventoryMovement(inventory_id=item.id, movement_type='in',
                    quantity=item.quantity, previous_quantity=0, new_quantity=item.quantity, reason='Bulk'))
                added.append(item.to_dict())
            except Exception as e:
                errors.append(f"Row {idx+1}: {str(e)}")
        db.session.commit()
        return jsonify({'message': f'Added {len(added)} items', 'added': len(added), 'errors': errors})
    except Exception as e:
        db.session.rollback(); return jsonify({'error': str(e)}), 500


@app.route('/api/inventory/categories', methods=['GET'])
def get_categories():
    try:
        global HAS_USER_DATA
        if not HAS_USER_DATA:
            return jsonify({
                "message": "No data available. Please upload CSV",
                "data": [],
                "todayRevenue": 0,
                "monthlyRevenue": 0,
                "totalRevenue": 0,
                "inventoryValue": 0,
                "products": []
            })
        return jsonify([c.to_dict() for c in InventoryCategory.query.all()])
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/inventory/low-stock', methods=['GET'])
def get_low_stock():
    try:
        global HAS_USER_DATA
        if not HAS_USER_DATA:
            return jsonify({
                "message": "No data available. Please upload CSV",
                "data": [],
                "todayRevenue": 0,
                "monthlyRevenue": 0,
                "totalRevenue": 0,
                "inventoryValue": 0,
                "products": []
            })
        items = Inventory.query.filter(
            Inventory.quantity <= Inventory.min_threshold, Inventory.is_active == True).all()
        return jsonify([i.to_dict() for i in items])
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/inventory/alerts', methods=['GET'])
def get_inventory_alerts():
    try:
        global HAS_USER_DATA
        if not HAS_USER_DATA:
            return jsonify({
                "message": "No data available. Please upload CSV",
                "data": [],
                "todayRevenue": 0,
                "monthlyRevenue": 0,
                "totalRevenue": 0,
                "inventoryValue": 0,
                "products": []
            })
        alerts = []
        for item in Inventory.query.filter(
                Inventory.quantity <= Inventory.min_threshold, Inventory.is_active == True).all():
            alerts.append({'product': item.product_name, 'sku': item.sku, 'status': 'low',
                'current': item.quantity, 'recommended': item.min_threshold * 2,
                'action': 'Restock', 'severity': 'high' if item.quantity == 0 else 'medium'})
        for item in Inventory.query.filter(
                Inventory.quantity >= Inventory.max_threshold, Inventory.is_active == True).all():
            alerts.append({'product': item.product_name, 'sku': item.sku, 'status': 'overstock',
                'current': item.quantity, 'recommended': item.max_threshold // 2,
                'action': 'Reduce', 'severity': 'low'})
        return jsonify(alerts)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/inventory/movements/<int:item_id>', methods=['GET'])
def get_inventory_movements(item_id):
    try:
        movements = InventoryMovement.query.filter_by(inventory_id=item_id).order_by(
            InventoryMovement.created_at.desc()).limit(50).all()
        return jsonify([m.to_dict() for m in movements])
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/inventory/stats', methods=['GET'])
def get_inventory_stats():
    try:
        global HAS_USER_DATA
        if not HAS_USER_DATA:
            return jsonify({
                "message": "No data available. Please upload CSV",
                "data": [],
                "todayRevenue": 0,
                "monthlyRevenue": 0,
                "totalRevenue": 0,
                "inventoryValue": 0,
                "products": []
            })
        total_val = round(db.session.query(db.func.sum(Inventory.quantity * Inventory.price)).filter(Inventory.is_active == True).scalar() or 0, 2)
        return jsonify({
            'total_items': Inventory.query.filter_by(is_active=True).count(),
            'total_quantity': int(db.session.query(db.func.sum(Inventory.quantity)).filter(Inventory.is_active == True).scalar() or 0),
            'total_value': total_val,
            'inventoryValue': total_val,
            'low_stock_count': Inventory.query.filter(Inventory.quantity <= Inventory.min_threshold, Inventory.is_active == True).count(),
            'categories_count': InventoryCategory.query.count(),
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ==================== CSV UPLOAD (FIXED) ====================

# ==================== UNIVERSAL CSV UPLOAD (paste this into app.py, replacing old upload route) ====================

@app.route('/api/upload/sales', methods=['POST'])
@app.route('/api/upload', methods=['POST'])
def upload_sales_file():
    """
    Universal CSV upload — accepts any column order, any date format.
    Required columns (case-insensitive): date, product, quantity, price
    Also accepts: product_name, qty, amount, cost, revenue as aliases.
    """
    try:
        global HAS_USER_DATA
        if 'file' not in request.files:
            return jsonify({'error': "Send file in multipart form-data field named 'file'"}), 400
        file = request.files['file']
        if not file or file.filename == '':
            return jsonify({'error': 'No file selected'}), 400

        ext = file.filename.rsplit('.', 1)[-1].lower() if '.' in file.filename else ''
        if ext not in ('csv', 'xlsx', 'xls', 'tsv', 'txt'):
            return jsonify({'error': f"Unsupported file type: .{ext}. Use CSV, XLSX, TSV or TXT."}), 400

        # ── Read file ────────────────────────────────────────────────
        raw = file.stream.read()

        if ext in ('xlsx', 'xls'):
            try:
                import openpyxl
                from io import BytesIO
                wb = openpyxl.load_workbook(BytesIO(raw), data_only=True)
                ws = wb.active
                rows = list(ws.iter_rows(values_only=True))
                if not rows:
                    return jsonify({'error': 'Empty spreadsheet'}), 400
                headers = [str(c).strip().lower() if c else '' for c in rows[0]]
                data_rows = [dict(zip(headers, [str(v).strip() if v is not None else '' for v in r])) for r in rows[1:]]
            except ImportError:
                return jsonify({'error': 'openpyxl not installed — use pip install openpyxl'}), 500
        else:
            # CSV / TSV / TXT
            import io as _io, csv as _csv
            text = raw.decode('utf-8', errors='replace')
            # Auto-detect delimiter
            sniffer = _csv.Sniffer()
            try:
                dialect = sniffer.sniff(text[:2048], delimiters=',;\t|')
            except Exception:
                dialect = _csv.excel  # fallback
            reader = _csv.DictReader(_io.StringIO(text), dialect=dialect)
            if reader.fieldnames is None:
                return jsonify({'error': 'Could not parse CSV headers'}), 400
            # Normalize keys
            fieldmap = { f.strip().lower(): f for f in reader.fieldnames if f }
            data_rows = []
            for row in reader:
                data_rows.append({ k.strip().lower(): (v or '').strip() for k, v in row.items() if k })

        if not data_rows:
            return jsonify({'error': 'File has no data rows'}), 400

        # ── Column alias resolution ──────────────────────────────────
        ALIASES = {
            'date':     ['date', 'sale_date', 'order_date', 'transaction_date', 'dt'],
            'product':  ['product', 'product_name', 'item', 'item_name', 'description', 'name', 'goods'],
            'quantity': ['quantity', 'qty', 'units', 'count', 'pieces', 'no_of_units'],
            'price':    ['price', 'amount', 'unit_price', 'rate', 'cost', 'revenue', 'mrp', 'selling_price'],
        }

        def find_col(row, keys):
            row_lower = { k.lower(): v for k, v in row.items() }
            for alias in keys:
                if alias in row_lower:
                    return row_lower[alias]
            return None

        DATE_FMTS = ['%Y-%m-%d','%d/%m/%Y','%d-%m-%Y','%m/%d/%Y','%Y/%m/%d','%d.%m.%Y','%d %b %Y','%d %B %Y']

        def parse_date(s):
            s = str(s).strip()
            for fmt in DATE_FMTS:
                try:
                    return datetime.strptime(s, fmt)
                except ValueError:
                    continue
            raise ValueError(f"Cannot parse date: '{s}'")

        rows_inserted = 0
        errors = []
        rows_to_process = []
        for row_num, row in enumerate(data_rows, start=2):
            if not any(row.values()): continue
            try:
                date_str = find_col(row, ALIASES['date'])
                product_name = find_col(row, ALIASES['product'])
                qty_str = find_col(row, ALIASES['quantity'])
                price_str = find_col(row, ALIASES['price'])

                if not all([date_str, product_name, qty_str, price_str]): continue

                sale_date = parse_date(date_str)
                product_name = str(product_name).strip()
                quantity = int(float(str(qty_str).replace(',', '')))
                price = float(str(price_str).replace(',', '').replace('₹', '').replace('$', '').strip())

                # Step 1: Filter invalid/negative values
                if quantity <= 0 or price <= 0: continue

                rows_to_process.append({
                    'date': sale_date,
                    'product': product_name,
                    'quantity': quantity,
                    'price': price,
                    'row_num': row_num
                })
            except Exception as e:
                errors.append(f"Row {row_num} (parsing): {str(e)}")

        # Step 2: Sort data by date
        rows_to_process.sort(key=lambda x: x['date'])

        # Step 3: Process and Store Data
        for row in rows_to_process:
            try:
                # Find or create inventory item
                inv = Inventory.query.filter(Inventory.product_name.ilike(row['product'])).first()
                if not inv:
                    import urllib.parse
                    encoded_name = urllib.parse.quote(row['product'])
                    image_url = f"https://picsum.photos/seed/{encoded_name}/400/300"
                    inv = Inventory(
                        sku=generate_sku(), product_name=row['product'],
                        quantity=row['quantity'], price=row['price'], cost=row['price'] * 0.6,
                        min_threshold=10, max_threshold=1000,
                        location='Main Warehouse', image_url=image_url
                    )
                    db.session.add(inv); db.session.flush()

                # Create sale record
                invoice = generate_invoice_number()
                total = row['price'] * row['quantity']
                sale = Sale(
                    invoice_number=invoice, sale_date=row['date'],
                    payment_method='cash', total=total, subtotal=total, tax=0, discount=0
                )
                db.session.add(sale); db.session.flush()

                # Create sale item
                db.session.add(SaleItem(
                    sale_id=sale.id, inventory_id=inv.id,
                    quantity=row['quantity'], unit_price=row['price'], total=total, discount=0
                ))

                # Update stock
                old_qty = inv.quantity
                inv.quantity += row['quantity'] # If importing sales history, we assume these were added to stock
                db.session.add(InventoryMovement(
                    inventory_id=inv.id, movement_type='in',
                    quantity=row['quantity'], previous_quantity=old_qty,
                    new_quantity=inv.quantity, reason='CSV import', reference=invoice
                ))
                rows_inserted += 1
            except Exception as row_err:
                errors.append(f"Row {row['row_num']} (storage): {str(row_err)}")

        db.session.commit()

        # Step 4: Auto-train, Forecast, and Validate after successful upload
        validation_results = []
        forecast_warnings = []
        try:
            # Retrain and validate all products using real data only
            val_output = validate_all_products()
            # validate_all_products returns a list on success, dict on error
            if isinstance(val_output, list):
                validation_results = val_output
            
            # Generate future demand predictions for products in this upload
            from models.forecast_engine import generate_future_forecast
            unique_product_names = {row['product'] for row in rows_to_process}

            for prod_name in unique_product_names:
                inv = Inventory.query.filter(Inventory.product_name.ilike(prod_name)).first()
                if not inv:
                    continue

                # Fetch real history for this product
                hist_rows = (
                    db.session.query(
                        db.func.date(Sale.sale_date).label("ds"),
                        db.func.sum(SaleItem.quantity).label("y")
                    )
                    .join(SaleItem, SaleItem.sale_id == Sale.id)
                    .filter(SaleItem.inventory_id == inv.id)
                    .group_by(db.func.date(Sale.sale_date))
                    .order_by(db.func.date(Sale.sale_date))
                    .all()
                )
                if not hist_rows:
                    continue

                df_hist = pd.DataFrame([{'ds': r.ds, 'y': float(r.y or 0)} for r in hist_rows])
                future_preds = generate_future_forecast(df_hist, days=30)

                # Skip if insufficient data (returns warning dict)
                if isinstance(future_preds, dict) and 'warning' in future_preds:
                    forecast_warnings.append(f"{prod_name}: {future_preds['warning']}")
                    continue

                # Persist only real XGBoost-derived predictions
                Forecast.query.filter_by(inventory_id=inv.id).delete()
                for p in future_preds:
                    db.session.add(Forecast(
                        inventory_id=inv.id,
                        forecast_date=p['date'].date() if hasattr(p['date'], 'date') else p['date'],
                        predicted_quantity=round(p['predicted'], 1),
                        confidence=0.75,
                        model_version="XGBoost-Hybrid v6"
                    ))
            db.session.commit()
            
            # Global unlock
            HAS_USER_DATA = True

        except Exception as ml_err:
            print(f"Intelligence Pipeline error during upload trigger: {ml_err}")

        acc_avg = (
            round(np.mean([r['accuracy'] for r in validation_results]), 2)
            if validation_results else 0
        )
        return jsonify({
            'message': f'Upload successful — {rows_inserted} rows processed',
            'rows_inserted': rows_inserted,
            'intelligence': {
                'accuracy_avg': acc_avg,
                'products_validated': len(validation_results),
                'forecast_warnings': forecast_warnings,
                'status': 'Ready' if validation_results else 'Upload more data for ML predictions'
            },
            'errors': errors[:20]
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Upload failed: {str(e)}'}), 500

# ==================== SALES ====================

@app.route('/api/sales/transactions', methods=['GET'])
def get_sales_transactions():
    try:
        global HAS_USER_DATA
        if not HAS_USER_DATA:
            return jsonify({
                "message": "No data available. Please upload CSV",
                "data": [],
                "todayRevenue": 0,
                "monthlyRevenue": 0,
                "totalRevenue": 0,
                "inventoryValue": 0,
                "products": []
            })
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 50, type=int)
        from flask import current_app
        query = Sale.query
        if not current_app.config.get('DEMO_MODE', False):
            query = query.filter(Sale.is_training_data == False)
        if request.args.get('start_date'):
            query = query.filter(Sale.sale_date >= datetime.fromisoformat(request.args['start_date']))
        if request.args.get('end_date'):
            query = query.filter(Sale.sale_date <= datetime.fromisoformat(request.args['end_date']))
        pagination = query.order_by(Sale.sale_date.desc()).paginate(
            page=page, per_page=per_page, error_out=False)
        return jsonify({'sales': [s.to_dict(include_items=True) for s in pagination.items],
                        'total': pagination.total, 'pages': pagination.pages, 'current_page': page})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/sales/create', methods=['POST'])
def create_sale():
    try:
        data = request.json
        if not data.get('items'): return jsonify({'error': 'No items'}), 400
        sale = Sale(invoice_number=generate_invoice_number(),
                    payment_method=data.get('payment_method', 'cash'),
                    notes=data.get('notes', ''))
        if data.get('customer_id'):
            customer = Customer.query.get(data['customer_id'])
            if customer: sale.customer = customer
        subtotal = 0
        for item_data in data['items']:
            inv = Inventory.query.get(item_data['inventory_id'])
            if not inv: return jsonify({'error': f'Product not found: {item_data["inventory_id"]}'}), 404
            if inv.quantity < item_data['quantity']:
                return jsonify({'error': f'Insufficient stock: {inv.product_name}'}), 400
            unit_price = float(item_data.get('unit_price', inv.price))
            discount = float(item_data.get('discount', 0))
            item_total = (unit_price * item_data['quantity']) - discount
            sale.items.append(SaleItem(inventory=inv, quantity=item_data['quantity'],
                unit_price=unit_price, discount=discount, total=item_total))
            subtotal += item_total
            old_qty = inv.quantity; inv.quantity -= item_data['quantity']
            db.session.add(InventoryMovement(inventory=inv, movement_type='out',
                quantity=item_data['quantity'], previous_quantity=old_qty,
                new_quantity=inv.quantity, reason='Sale', reference=sale.invoice_number))
        sale.subtotal = subtotal
        sale.discount = float(data.get('discount', 0))
        sale.tax = float(data.get('tax', 0))
        sale.total = subtotal - sale.discount + sale.tax
        db.session.add(sale); db.session.commit()
        return jsonify({'message': 'Sale created', 'sale': sale.to_dict(include_items=True)}), 201
    except Exception as e:
        db.session.rollback(); return jsonify({'error': str(e)}), 500


@app.route('/api/sales/transaction/<int:sale_id>', methods=['GET'])
def get_sale_transaction(sale_id):
    try:
        sale = Sale.query.get(sale_id)
        return jsonify(sale.to_dict(include_items=True)) if sale else (jsonify({'error': 'Not found'}), 404)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/sales/stats', methods=['GET'])
def get_sales_stats():
    try:
        global HAS_USER_DATA
        if not HAS_USER_DATA:
            return jsonify({
                "message": "No data available. Please upload CSV",
                "data": [],
                "todayRevenue": 0,
                "monthlyRevenue": 0,
                "totalRevenue": 0,
                "inventoryValue": 0,
                "products": []
            })
            
        today_date = date.today()
        from flask import current_app
        is_demo = current_app.config.get('DEMO_MODE', False)
        
        # todayRevenue = sum(quantity * price WHERE date == today)
        today_query = db.session.query(db.func.sum(Sale.total)).filter(
            db.func.date(Sale.sale_date) == today_date
        )
        if not is_demo:
            today_query = today_query.filter(Sale.is_training_data == False)
        today_rev = today_query.scalar() or 0

        # monthlyRevenue = sum for current month
        month_start = today_date.replace(day=1)
        month_query = db.session.query(db.func.sum(Sale.total)).filter(
            Sale.sale_date >= month_start
        )
        if not is_demo:
            month_query = month_query.filter(Sale.is_training_data == False)
        month_rev = month_query.scalar() or 0

        # totalRevenue = full dataset
        total_query = db.session.query(db.func.sum(Sale.total))
        if not is_demo:
            total_query = total_query.filter(Sale.is_training_data == False)
        total_rev = total_query.scalar() or 0
        
        txn_query = Sale.query
        if not is_demo:
            txn_query = txn_query.filter(Sale.is_training_data == False)

        return jsonify({
            'todayRevenue': round(today_rev, 2),
            'monthlyRevenue': round(month_rev, 2),
            'totalRevenue': round(total_rev, 2),
            'today_sales': round(today_rev, 2),
            'month_sales': round(month_rev, 2),
            'total_sales': round(total_rev, 2),
            'total_transactions': txn_query.count(),
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/sales/history', methods=['GET'])
def get_sales_history():
    try:
        if not has_user_data(): return jsonify([])
        limit = request.args.get('limit', 100, type=int)
        from flask import current_app
        query = Sale.query
        if not current_app.config.get('DEMO_MODE', False):
            query = query.filter(Sale.is_training_data == False)
        sales = query.order_by(Sale.sale_date.desc()).limit(limit).all()
        history = []
        for sale in sales:
            for item in sale.items:
                history.append({'date': sale.sale_date.strftime('%Y-%m-%d'),
                    'invoice_number': sale.invoice_number,
                    'product': item.inventory.product_name if item.inventory else 'Unknown',
                    'quantity': item.quantity, 'price': item.unit_price, 'revenue': item.total})
        return jsonify(history)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ==================== CUSTOMERS ====================

@app.route('/api/customers', methods=['GET'])
def get_customers():
    try:
        return jsonify([c.to_dict() for c in Customer.query.order_by(Customer.name).all()])
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/customers/add', methods=['POST'])
def add_customer():
    try:
        data = request.json
        if not data.get('name'): return jsonify({'error': 'Name required'}), 400
        c = Customer(name=data['name'], email=data.get('email'),
                     phone=data.get('phone'), address=data.get('address'))
        db.session.add(c); db.session.commit()
        return jsonify({'message': 'Customer added', 'customer': c.to_dict()}), 201
    except Exception as e:
        db.session.rollback(); return jsonify({'error': str(e)}), 500


# ==================== FORECASTING ====================

@app.route('/api/forecast/data', methods=['GET'])
def get_forecast_data():
    try:
        global HAS_USER_DATA
        if not HAS_USER_DATA:
            return jsonify({
                "message": "No data available. Please upload CSV",
                "data": [],
                "todayRevenue": 0,
                "monthlyRevenue": 0,
                "totalRevenue": 0,
                "inventoryValue": 0,
                "products": []
            })
        days = request.args.get('days', 30, type=int)
        product_id = request.args.get('product_id', type=int)
        from flask import current_app
        is_demo = current_app.config.get('DEMO_MODE', False)
        
        query = db.session.query(db.func.date(Sale.sale_date).label('date'),
                                 db.func.sum(SaleItem.quantity).label('quantity')).join(SaleItem)
        if not is_demo:
            query = query.filter(SaleItem.is_training_data == False)
        if product_id: query = query.filter(SaleItem.inventory_id == product_id)
        historical = query.group_by(db.func.date(Sale.sale_date)).order_by('date').all()
        fq = Forecast.query.filter(Forecast.forecast_date >= date.today(),
                                   Forecast.forecast_date <= date.today() + timedelta(days=days))
        if product_id: fq = fq.filter_by(inventory_id=product_id)
        result = []
        for row in historical[-90:]:
            result.append({'date': row.date.isoformat() if isinstance(row.date, date) else row.date,
                           'actual': int(row.quantity), 'predicted': None, 'lower': None, 'upper': None})
        for f in fq.order_by(Forecast.forecast_date).all():
            result.append({'date': f.forecast_date.isoformat(), 'actual': None,
                'predicted': int(f.predicted_quantity),
                'lower': int(f.lower_bound) if f.lower_bound else None,
                'upper': int(f.upper_bound) if f.upper_bound else None})
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/forecast/generate', methods=['POST'])
def generate_forecast():
    """
    Generate production-ready forecasts using the unified XGBoost Hybrid Engine.
    Only generates forecasts from real uploaded CSV data — no synthetic fallbacks.
    Requires at least 30 days of history per product.
    """
    try:
        global HAS_USER_DATA
        if not HAS_USER_DATA:
            return jsonify({
                "message": "No data available. Please upload CSV",
                "data": [],
                "todayRevenue": 0,
                "monthlyRevenue": 0,
                "totalRevenue": 0,
                "inventoryValue": 0,
                "products": []
            })

        from models.forecast_engine import generate_future_forecast
        data = request.json or {}
        days = data.get('days', 30)
        p_id = data.get('product_id')

        products = []
        if p_id:
            prod = Inventory.query.get(p_id)
            if prod: products = [prod]
        else:
            products = Inventory.query.filter_by(is_active=True).all()

        if not products:
            return jsonify({'message': 'No active products found', 'forecasts_generated': 0})

        count = 0
        skipped = []
        for prod in products:
            # Fetch real sales history only
            rows = (
                db.session.query(
                    db.func.date(Sale.sale_date).label("ds"),
                    db.func.sum(SaleItem.quantity).label("y"),
                )
                .join(SaleItem, SaleItem.sale_id == Sale.id)
                .filter(SaleItem.inventory_id == prod.id)
                .group_by(db.func.date(Sale.sale_date))
                .order_by(db.func.date(Sale.sale_date))
                .all()
            )

            if not rows:
                skipped.append(f"{prod.product_name}: no sales history")
                continue

            df_raw = pd.DataFrame([{'ds': pd.to_datetime(r.ds), 'y': float(r.y or 0)} for r in rows])
            result = generate_future_forecast(df_raw, days=days)

            # If result is a warning dict, skip — do NOT generate synthetic forecasts
            if isinstance(result, dict) and 'warning' in result:
                skipped.append(f"{prod.product_name}: {result['warning']}")
                continue

            # Clear old forecasts and persist new real predictions
            Forecast.query.filter_by(inventory_id=prod.id).delete()
            for p in result:
                db.session.add(Forecast(
                    inventory_id=prod.id,
                    forecast_date=p['date'].date() if hasattr(p['date'], 'date') else p['date'],
                    predicted_quantity=round(p['predicted'], 1),
                    confidence=0.75,
                    model_version='xgboost_hybrid_v6'
                ))
            count += 1

        db.session.commit()
        return jsonify({
            'message': f'Generated forecasts for {count} products',
            'forecasts_generated': count,
            'skipped': skipped,
            'days_ahead': days
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# ==================== SOCIAL / PRODUCT-WISE SENTIMENT ====================

@app.route('/api/social/sentiment', methods=['GET'])
def get_sentiment_data():
    """
    Returns PRODUCT-WISE sentiment.
    Optional query param: ?product=iPhone
    """
    try:
        if not has_user_data(): return jsonify([])
        product_filter = request.args.get('product', None)
        # Try DB first; falls back to live NewsAPI call
        result = social_engine.get_product_sentiment_from_db(product_filter)
        if not result:
            # Return a helpful empty state rather than 500
            result = []
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/social/products', methods=['GET'])
def get_product_list():
    """Return list of product names that have sentiment data."""
    try:
        if not has_user_data(): return jsonify([])
        result = social_engine.get_product_sentiment_from_db()
        products = [r['product'] for r in result]
        return jsonify(products)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/social/trending', methods=['GET'])
def get_trending():
    try:
        if not has_user_data(): return jsonify([])
        products = Inventory.query.filter_by(is_active=True).limit(10).all()
        result = []
        for product in products:
            mentions = SocialMediaPost.query.filter(
                SocialMediaPost.content.ilike(f'%{product.product_name}%')).count()
            if mentions > 0:
                avg_s = db.session.query(db.func.avg(SocialMediaPost.sentiment_score)).filter(
                    SocialMediaPost.content.ilike(f'%{product.product_name}%')).scalar() or 0
                score = min(100, int(mentions * 10 + (float(avg_s) + 1) * 25))
                result.append({'name': product.product_name, 'score': score, 'mentions': mentions,
                    'change': f"+{np.random.randint(5,20)}%",
                    'sentiment': 'positive' if float(avg_s) > 0.2 else 'neutral'})
        result = sorted(result, key=lambda x: x['score'], reverse=True)[:10]
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/social/collect-now', methods=['POST'])
def trigger_social_collection():
    try:
        posts = social_engine.collect_all_platforms(app)
        return jsonify({'message': 'Collection done', 'posts_collected': len(posts),
                        'timestamp': datetime.utcnow().isoformat()})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/social/stats/realtime', methods=['GET'])
def get_realtime_social_stats():
    try:
        if not has_user_data():
            return jsonify({
                'total_posts': 0, 'total_engagement': 0, 'average_sentiment': 0,
                'platforms': {}, 'last_updated': datetime.utcnow().isoformat()
            })
        cutoff = datetime.utcnow() - timedelta(hours=24)
        recent = SocialMediaPost.query.filter(SocialMediaPost.collected_at >= cutoff).all()
        scores = [p.sentiment_score for p in recent if p.sentiment_score is not None]
        platforms = {}
        for p in recent:
            if p.platform not in platforms:
                platforms[p.platform] = {'posts': 0, 'engagement': 0, 'positive': 0, 'neutral': 0, 'negative': 0}
            platforms[p.platform]['posts'] += 1
            platforms[p.platform]['engagement'] += p.engagement
            platforms[p.platform][p.sentiment_class or 'neutral'] += 1
        return jsonify({'total_posts': len(recent), 'total_engagement': sum(p.engagement for p in recent),
                        'average_sentiment': round(float(np.mean(scores)), 3) if scores else 0,
                        'platforms': platforms, 'last_updated': datetime.utcnow().isoformat()})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/social/trending/hashtags', methods=['GET'])
def get_trending_hashtags():
    try:
        if not has_user_data(): return jsonify([])
        cutoff = datetime.utcnow() - timedelta(hours=48)
        posts = SocialMediaPost.query.filter(SocialMediaPost.collected_at >= cutoff,
                                             SocialMediaPost.hashtags.isnot(None)).all()
        counts = {}
        for p in posts:
            for tag in (p.hashtags or '').split(','):
                tag = tag.strip().lower()
                if not tag or len(tag) < 3: continue
                if tag not in counts: counts[tag] = {'count': 0, 'engagement': 0, 'sentiment': []}
                counts[tag]['count'] += 1; counts[tag]['engagement'] += p.engagement
                if p.sentiment_score is not None: counts[tag]['sentiment'].append(p.sentiment_score)
        trending = []
        for tag, d in counts.items():
            avg_s = float(np.mean(d['sentiment'])) if d['sentiment'] else 0.0
            trending.append({'hashtag': f'#{tag}', 'count': d['count'],
                'engagement': d['engagement'], 'avg_sentiment': round(avg_s, 3),
                'trend_score': round(d['count'] * (1 + avg_s), 3)})
        return jsonify(sorted(trending, key=lambda x: x['trend_score'], reverse=True)[:20])
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/social/viral-posts', methods=['GET'])
def get_viral_posts():
    try:
        if not has_user_data(): return jsonify([])
        posts = SocialMediaPost.query.filter(SocialMediaPost.engagement > 10).order_by(
            SocialMediaPost.engagement.desc()).limit(20).all()
        return jsonify([p.to_dict() for p in posts])
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/social/posts', methods=['GET'])
def get_social_posts():
    try:
        if not has_user_data(): return jsonify([])
        limit = request.args.get('limit', 50, type=int)
        product = request.args.get('product', None)
        query = SocialMediaPost.query
        if product:
            query = query.filter(SocialMediaPost.content.ilike(f'%{product}%'))
        posts = query.order_by(SocialMediaPost.collected_at.desc()).limit(limit).all()
        return jsonify([p.to_dict() for p in posts])
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ==================== AI PREDICTION ====================

@app.route('/api/forecast/social-prediction', methods=['POST'])
def generate_social_prediction():
    try:
        data = request.json or {}
        product_id = data.get('product_id'); days_ahead = data.get('days', 30)
        if not product_id: return jsonify({'error': 'product_id required'}), 400
        product = Inventory.query.get(product_id)
        if not product: return jsonify({'error': 'Product not found'}), 404
        prediction = social_engine.ai_demand_prediction(product.product_name, days_ahead=days_ahead)
        multiplier = prediction['social_multiplier']
        avg_qty = float(db.session.query(db.func.avg(SaleItem.quantity)).join(Sale).filter(
            Sale.sale_date >= datetime.now() - timedelta(days=90),
            SaleItem.inventory_id == product_id).scalar() or 10)
        for i in range(1, days_ahead + 1):
            fd = date.today() + timedelta(days=i)
            predicted = float(avg_qty * multiplier * (1 + 0.002 * i))
            existing = Forecast.query.filter_by(inventory_id=product_id, forecast_date=fd).first()
            if existing:
                existing.predicted_quantity = predicted
                existing.lower_bound = predicted * 0.80
                existing.upper_bound = predicted * 1.30
                existing.confidence = 0.85
                existing.model_version = 'ai_social_boost_v4'
            else:
                db.session.add(Forecast(
                    inventory_id=product_id, forecast_date=fd,
                    predicted_quantity=predicted, lower_bound=predicted * 0.80,
                    upper_bound=predicted * 1.30, confidence=0.85, 
                    model_version='ai_social_boost_v4'
                ))
        db.session.commit()
        return jsonify({'message': 'AI forecast generated', 'product': product.product_name,
            'social_multiplier': multiplier, 'social_impact': f"{((multiplier-1)*100):+.1f}%",
            'ai_prediction': prediction['prediction_text'],
            'articles_analyzed': prediction['articles_analyzed']})
    except Exception as e:
        db.session.rollback(); return jsonify({'error': str(e)}), 500


@app.route('/api/forecast/social-impact/<int:product_id>', methods=['GET'])
def get_social_impact(product_id):
    try:
        product = Inventory.query.get(product_id)
        if not product: return jsonify({'error': 'Not found'}), 404
        features = social_engine.extract_social_features(product.product_name, days_back=7)
        multiplier = social_engine.calculate_social_multiplier(features)
        return jsonify({'product': product.product_name, 'social_multiplier': round(multiplier, 2),
            'impact_percentage': f"{((multiplier-1)*100):+.1f}%",
            'features': {k: round(v, 3) if isinstance(v, float) else v for k, v in features.items()},
            'interpretation': {
                'demand_impact': ('High increase' if multiplier > 1.5 else 'Moderate increase'
                                  if multiplier > 1.2 else 'Slight increase' if multiplier > 1.0 else 'Decrease'),
                'recommendation': ('Increase stock' if multiplier > 1.3 else
                                   'Monitor closely' if multiplier > 1.0 else 'Reduce stock')}})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/social/ai-analyze', methods=['POST'])
def ai_analyze_topic():
    try:
        data = request.json or {}
        topic = data.get('topic', 'technology'); days = data.get('days', 7)
        prediction = social_engine.ai_demand_prediction(topic, days_ahead=days)
        features = social_engine.extract_social_features(topic, days_back=days)
        multiplier = social_engine.calculate_social_multiplier(features)
        return jsonify({'topic': topic, 'ai_analysis': prediction['prediction_text'],
            'social_multiplier': multiplier, 'impact': f"{((multiplier-1)*100):+.1f}%",
            'stats': {'articles_analyzed': prediction['articles_analyzed'],
                      'avg_sentiment': prediction['avg_sentiment'],
                      'positive_pct': prediction['positive_pct'],
                      'mention_volume': features['mention_volume']}})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ==================== HEALTH ====================

@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({'status': 'healthy', 'message': 'DemandIQ API running',
                    'timestamp': datetime.utcnow().isoformat(), 'version': '3.0.0'})


@app.errorhandler(404)
def not_found(e):
    return jsonify({'error': 'Endpoint not found'}), 404


@app.errorhandler(500)
def internal_error(e):
    db.session.rollback(); return jsonify({'error': 'Internal server error'}), 500
    
    
"""
Validation API Routes — paste these into your backend/app.py

Import at top of app.py:
    from models.validation_engine import validate_product_prediction, validate_all_products

Then add these routes anywhere in app.py before the if __name__ == '__main__' block.
"""

# ── ADD THIS IMPORT AT TOP OF app.py ─────────────────────────────────────────
# from models.validation_engine import validate_product_prediction, validate_all_products
# (copy validation_engine.py to backend/models/validation_engine.py)


# ─────────────────────────────────────────────────────────────────────────────
# POST /api/validate-prediction
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/validate-prediction", methods=["POST"])
def run_validation():
    """
    Validate prediction accuracy for a specific product.
    Request body (JSON): { "product_id": 5, "model_choice": "xgboost" }
    """
    try:
        if not has_user_data():
            return jsonify({
                'success': False,
                'error': 'No data available. Please upload CSV',
                'metrics': {'mae': 0, 'rmse': 0, 'mape': 0, 'accuracy': 0}
            })

        from models.validation_engine import validate_product_prediction
        data = request.json or {}
        product_id = data.get("product_id") or data.get("productId")
        model_choice = data.get("model_choice") or data.get("modelChoice", "xgboost")

        if product_id is not None:
            try:
                product_id = int(product_id)
            except (TypeError, ValueError):
                product_id = None

        result = validate_product_prediction(
            product_id=product_id,
            db=db,
            Sale=Sale,
            SaleItem=SaleItem,
            Inventory=Inventory,
            model_choice=model_choice
        )
        return jsonify(result)

    except Exception as e:
        return jsonify({"success": False, "error": f"Validation call failed: {str(e)}"}), 500


# ─────────────────────────────────────────────────────────────────────────────
# GET /api/validate-prediction/summary
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/validate-prediction/summary", methods=["GET"])
def validation_summary():
    """
    Run validation for all active products and return a ranked leaderboard.
    Returns empty state if no CSV data has been uploaded.
    """
    try:
        if not has_user_data():
            return jsonify({
                'error': 'No data available. Please upload CSV',
                'products_validated': 0
            })

        from models.validation_engine import validate_all_products
        # Call with no arguments — validate_all_products handles DB imports internally
        results = validate_all_products()
        return jsonify(results)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ─────────────────────────────────────────────────────────────────────────────
# GET /api/validate-prediction/products
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/validate-prediction/products", methods=["GET"])
def validation_products():
    """
    Returns list of products that have >= 14 distinct sale days.
    No fallback — returns empty list if no products qualify.
    """
    try:
        if not has_user_data(): return jsonify([])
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
            .having(func.count(func.distinct(func.date(Sale.sale_date))) >= 14)
            .order_by(Inventory.product_name)
            .all()
        )

        return jsonify([
            {"id": r.id, "name": r.product_name, "sale_days": r.sale_days}
            for r in rows
        ])

    except Exception as e:
        return jsonify({"error": str(e)}), 500



# ==================== MAIN ====================
if __name__ == '__main__':
    print("\n" + "="*60)
    print("🚀 DemandIQ v3 — Product-Wise Sentiment Platform")
    print("="*60)
    print("📰 News data:    NewsAPI  ✅")
    print("🤖 AI engine:    OpenRouter (mistral-7b)  ✅")
    print("📦 Sentiment:    Product-wise  ✅")
    print("📤 CSV Upload:   Fixed  ✅")
    print("="*60)
    # Start news collection in background (non-blocking)
    start_social_collection(app)
    app.run(debug=True, host='0.0.0.0', port=5000)