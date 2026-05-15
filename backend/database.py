from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

# ==================== USER MODELS ====================

class User(db.Model):
    """User accounts"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default='staff')  # admin, manager, staff, viewer
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'role': self.role,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


# ==================== INVENTORY MODELS ====================

class InventoryCategory(db.Model):
    """Product categories"""
    __tablename__ = 'inventory_categories'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    products = db.relationship('Inventory', backref='category', lazy=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'product_count': len(self.products)
        }


class Inventory(db.Model):
    """Inventory items"""
    __tablename__ = 'inventory'
    
    id = db.Column(db.Integer, primary_key=True)
    sku = db.Column(db.String(50), unique=True, nullable=False)
    product_name = db.Column(db.String(200), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('inventory_categories.id'))
    quantity = db.Column(db.Integer, default=0)
    price = db.Column(db.Float, nullable=False)
    cost = db.Column(db.Float)
    min_threshold = db.Column(db.Integer, default=10)
    max_threshold = db.Column(db.Integer, default=1000)
    image_url = db.Column(db.String(500))
    description = db.Column(db.Text)
    supplier = db.Column(db.String(200))
    location = db.Column(db.String(100))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def get_status(self):
        if self.quantity <= self.min_threshold:
            return 'low'
        elif self.quantity >= self.max_threshold:
            return 'overstock'
        else:
            return 'optimal'
    
    def to_dict(self):
        return {
            'id': self.id,
            'sku': self.sku,
            'product_name': self.product_name,
            'category': self.category.name if self.category else None,
            'quantity': self.quantity,
            'price': self.price,
            'cost': self.cost,
            'min_threshold': self.min_threshold,
            'max_threshold': self.max_threshold,
            'image_url': self.image_url,
            'description': self.description,
            'supplier': self.supplier,
            'location': self.location,
            'status': self.get_status(),
            'value': self.quantity * self.price,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class InventoryMovement(db.Model):
    """Track inventory changes"""
    __tablename__ = 'inventory_movements'
    
    id = db.Column(db.Integer, primary_key=True)
    inventory_id = db.Column(db.Integer, db.ForeignKey('inventory.id'), nullable=False)
    movement_type = db.Column(db.String(20), nullable=False)  # in, out, adjustment, return
    quantity = db.Column(db.Integer, nullable=False)
    previous_quantity = db.Column(db.Integer)
    new_quantity = db.Column(db.Integer)
    reason = db.Column(db.String(200))
    reference = db.Column(db.String(100))  # PO number, sale ID, etc.
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    inventory = db.relationship('Inventory', backref='movements')
    user = db.relationship('User', backref='movements')
    
    def to_dict(self):
        return {
            'id': self.id,
            'product_name': self.inventory.product_name if self.inventory else None,
            'movement_type': self.movement_type,
            'quantity': self.quantity,
            'previous_quantity': self.previous_quantity,
            'new_quantity': self.new_quantity,
            'reason': self.reason,
            'reference': self.reference,
            'user': self.user.username if self.user else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


# ==================== SALES MODELS ====================

class Customer(db.Model):
    """Customer information"""
    __tablename__ = 'customers'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(120), unique=True)
    phone = db.Column(db.String(20))
    address = db.Column(db.Text)
    loyalty_points = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    sales = db.relationship('Sale', backref='customer', lazy=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'phone': self.phone,
            'address': self.address,
            'loyalty_points': self.loyalty_points,
            'total_purchases': len(self.sales),
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Sale(db.Model):
    """Sales transactions"""
    __tablename__ = 'sales'
    
    id = db.Column(db.Integer, primary_key=True)
    invoice_number = db.Column(db.String(50), unique=True, nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'))
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    sale_date = db.Column(db.DateTime, default=datetime.utcnow)
    subtotal = db.Column(db.Float, default=0)
    discount = db.Column(db.Float, default=0)
    tax = db.Column(db.Float, default=0)
    total = db.Column(db.Float, nullable=False)
    payment_method = db.Column(db.String(50))
    payment_status = db.Column(db.String(20), default='completed')  # pending, completed, refunded
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    # Data isolation flag: True = seeder/training data, False = real CSV-uploaded business data
    is_training_data = db.Column(db.Boolean, default=False, nullable=False)
    
    # Relationships
    items = db.relationship('SaleItem', backref='sale', lazy=True, cascade='all, delete-orphan')
    user = db.relationship('User', backref='sales')
    
    def to_dict(self, include_items=False):
        data = {
            'id': self.id,
            'invoice_number': self.invoice_number,
            'customer': self.customer.to_dict() if self.customer else None,
            'user': self.user.username if self.user else None,
            'sale_date': self.sale_date.isoformat() if self.sale_date else None,
            'subtotal': self.subtotal,
            'discount': self.discount,
            'tax': self.tax,
            'total': self.total,
            'payment_method': self.payment_method,
            'payment_status': self.payment_status,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'is_training_data': self.is_training_data
        }
        
        if include_items:
            data['items'] = [item.to_dict() for item in self.items]
        
        return data


class SaleItem(db.Model):
    """Individual items in a sale"""
    __tablename__ = 'sale_items'
    
    id = db.Column(db.Integer, primary_key=True)
    sale_id = db.Column(db.Integer, db.ForeignKey('sales.id'), nullable=False)
    inventory_id = db.Column(db.Integer, db.ForeignKey('inventory.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)
    discount = db.Column(db.Float, default=0)
    total = db.Column(db.Float, nullable=False)
    # Data isolation flag: True = seeder/training data, False = real CSV-uploaded business data
    is_training_data = db.Column(db.Boolean, default=False, nullable=False)
    
    # Relationships
    inventory = db.relationship('Inventory', backref='sale_items')
    
    def to_dict(self):
        return {
            'id': self.id,
            'product_name': self.inventory.product_name if self.inventory else None,
            'sku': self.inventory.sku if self.inventory else None,
            'quantity': self.quantity,
            'unit_price': self.unit_price,
            'discount': self.discount,
            'total': self.total,
            'is_training_data': self.is_training_data
        }


# ==================== FORECAST MODELS ====================

class Forecast(db.Model):
    """ML forecast predictions"""
    __tablename__ = 'forecasts'
    
    id = db.Column(db.Integer, primary_key=True)
    inventory_id = db.Column(db.Integer, db.ForeignKey('inventory.id'))
    forecast_date = db.Column(db.Date, nullable=False)
    predicted_quantity = db.Column(db.Float, nullable=False)
    lower_bound = db.Column(db.Float)
    upper_bound = db.Column(db.Float)
    confidence = db.Column(db.Float)
    model_version = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    inventory = db.relationship('Inventory', backref='forecasts')
    
    def to_dict(self):
        return {
            'id': self.id,
            'product_name': self.inventory.product_name if self.inventory else 'All Products',
            'sku': self.inventory.sku if self.inventory else None,
            'forecast_date': self.forecast_date.isoformat() if self.forecast_date else None,
            'predicted_quantity': round(self.predicted_quantity, 2),
            'lower_bound': round(self.lower_bound, 2) if self.lower_bound else None,
            'upper_bound': round(self.upper_bound, 2) if self.upper_bound else None,
            'confidence': self.confidence,
            'model_version': self.model_version
        }


# ==================== SOCIAL MEDIA MODELS ====================

class SocialMediaPost(db.Model):
    """Social media posts"""
    __tablename__ = 'social_media_posts'
    
    id = db.Column(db.Integer, primary_key=True)
    platform = db.Column(db.String(50), nullable=False)  # Instagram, Reddit, Twitter
    post_id = db.Column(db.String(200), unique=True, nullable=False)
    content = db.Column(db.Text)
    author = db.Column(db.String(200))
    sentiment_score = db.Column(db.Float)
    sentiment_class = db.Column(db.String(20))  # positive, neutral, negative
    engagement = db.Column(db.Integer, default=0)
    hashtags = db.Column(db.Text)
    mentions = db.Column(db.Text)
    post_date = db.Column(db.DateTime)
    collected_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'platform': self.platform,
            'post_id': self.post_id,
            'content': self.content[:200] + '...' if len(self.content) > 200 else self.content,
            'author': self.author,
            'sentiment_score': self.sentiment_score,
            'sentiment_class': self.sentiment_class,
            'engagement': self.engagement,
            'hashtags': self.hashtags.split(',') if self.hashtags else [],
            'post_date': self.post_date.isoformat() if self.post_date else None,
            'collected_at': self.collected_at.isoformat() if self.collected_at else None
        }


# ==================== ANALYTICS MODELS ====================

class Alert(db.Model):
    """System alerts"""
    __tablename__ = 'alerts'
    
    id = db.Column(db.Integer, primary_key=True)
    alert_type = db.Column(db.String(50), nullable=False)  # low_stock, high_demand, etc.
    severity = db.Column(db.String(20), default='info')  # info, warning, critical
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text)
    is_read = db.Column(db.Boolean, default=False)
    is_resolved = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    resolved_at = db.Column(db.DateTime)
    
    def to_dict(self):
        return {
            'id': self.id,
            'alert_type': self.alert_type,
            'severity': self.severity,
            'title': self.title,
            'message': self.message,
            'is_read': self.is_read,
            'is_resolved': self.is_resolved,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'resolved_at': self.resolved_at.isoformat() if self.resolved_at else None
        }


def init_db(app):
    """Initialize database"""
    db.init_app(app)
    with app.app_context():
        db.create_all()
        print("✅ Database initialized successfully!")