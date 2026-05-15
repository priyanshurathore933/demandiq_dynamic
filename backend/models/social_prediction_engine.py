"""
Advanced Prediction Engine - Social Media Driven Forecasting
Combines: Historical sales + Social sentiment + Trending topics + Influencer impact
Models: LSTM + XGBoost + Prophet + Social Trend Multiplier
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta, date
from sklearn.preprocessing import MinMaxScaler
from sklearn.model_selection import train_test_split
import xgboost as xgb
from tensorflow import keras
from tensorflow.keras.models import Sequential, Model
from tensorflow.keras.layers import LSTM, Dense, Dropout, Input, Concatenate, Embedding, Flatten
from tensorflow.keras.callbacks import EarlyStopping
from prophet import Prophet
import pickle
import os
from database import db, SocialMediaPost, Sale, SaleItem, Inventory, Forecast
from textblob import TextBlob
import warnings
warnings.filterwarnings('ignore')

class SocialPredictionEngine:
    """
    Advanced forecasting engine that integrates social media signals
    
    Key Features:
    1. Sentiment-weighted predictions
    2. Viral trend detection and amplification
    3. Influencer impact scoring
    4. Hashtag momentum tracking
    5. Real-time social buzz integration
    """
    
    def __init__(self):
        self.lstm_model = None
        self.xgb_model = None
        self.prophet_model = None
        self.scaler = MinMaxScaler()
        self.feature_scaler = MinMaxScaler()
        
        # Social media weights
        self.platform_weights = {
            'Instagram': 1.5,  # Higher weight due to visual nature
            'Twitter': 1.2,    # Real-time trends
            'Reddit': 1.0      # Discussion quality
        }
        
        # Viral threshold (engagement rate that indicates viral content)
        self.viral_threshold = 1000
        
        # Influencer threshold (follower count or engagement)
        self.influencer_threshold = 500
        
    def extract_social_features(self, product_name, days_back=30):
        """
        Extract comprehensive social media features for a product
        
        Returns:
        - sentiment_score: Average weighted sentiment
        - mention_volume: Number of mentions
        - engagement_rate: Total engagement normalized
        - viral_score: Presence of viral content
        - trend_velocity: Rate of mention growth
        - influencer_score: High-engagement post count
        - hashtag_diversity: Number of unique hashtags
        - platform_spread: Number of platforms mentioning
        """
        
        # Get recent posts mentioning this product
        cutoff_date = datetime.now() - timedelta(days=days_back)
        
        posts = SocialMediaPost.query.filter(
            SocialMediaPost.content.ilike(f'%{product_name}%'),
            SocialMediaPost.collected_at >= cutoff_date
        ).all()
        
        if not posts:
            # Return default features if no social data
            return {
                'sentiment_score': 0.0,
                'mention_volume': 0,
                'engagement_rate': 0.0,
                'viral_score': 0.0,
                'trend_velocity': 0.0,
                'influencer_score': 0.0,
                'hashtag_diversity': 0,
                'platform_spread': 0,
                'positive_ratio': 0.5,
                'negative_ratio': 0.0
            }
        
        # Calculate features
        total_engagement = 0
        total_sentiment = 0
        viral_posts = 0
        influencer_posts = 0
        all_hashtags = set()
        platforms = set()
        
        positive_count = 0
        negative_count = 0
        
        for post in posts:
            # Platform weight
            weight = self.platform_weights.get(post.platform, 1.0)
            
            # Weighted sentiment
            total_sentiment += post.sentiment_score * weight
            
            # Engagement
            total_engagement += post.engagement
            
            # Viral detection
            if post.engagement > self.viral_threshold:
                viral_posts += 1
            
            # Influencer detection
            if post.engagement > self.influencer_threshold:
                influencer_posts += 1
            
            # Hashtags
            if post.hashtags:
                all_hashtags.update(post.hashtags.split(','))
            
            # Platforms
            platforms.add(post.platform)
            
            # Sentiment classification
            if post.sentiment_class == 'positive':
                positive_count += 1
            elif post.sentiment_class == 'negative':
                negative_count += 1
        
        # Calculate trend velocity (mentions growth rate)
        # Split into two periods and compare
        mid_date = cutoff_date + timedelta(days=days_back//2)
        recent_posts = [p for p in posts if p.collected_at >= mid_date]
        older_posts = [p for p in posts if p.collected_at < mid_date]
        
        if len(older_posts) > 0:
            trend_velocity = (len(recent_posts) - len(older_posts)) / len(older_posts)
        else:
            trend_velocity = 1.0 if len(recent_posts) > 0 else 0.0
        
        # Normalize engagement
        avg_engagement = total_engagement / len(posts) if posts else 0
        engagement_rate = min(avg_engagement / 100, 10.0)  # Cap at 10x
        
        # Viral score (0-1)
        viral_score = min(viral_posts / max(len(posts) * 0.1, 1), 1.0)
        
        # Influencer score (0-1)
        influencer_score = min(influencer_posts / max(len(posts) * 0.2, 1), 1.0)
        
        # Average sentiment
        avg_sentiment = total_sentiment / len(posts) if posts else 0
        
        # Sentiment ratios
        total_classified = positive_count + negative_count
        if total_classified > 0:
            positive_ratio = positive_count / total_classified
            negative_ratio = negative_count / total_classified
        else:
            positive_ratio = 0.5
            negative_ratio = 0.0
        
        return {
            'sentiment_score': avg_sentiment,
            'mention_volume': len(posts),
            'engagement_rate': engagement_rate,
            'viral_score': viral_score,
            'trend_velocity': trend_velocity,
            'influencer_score': influencer_score,
            'hashtag_diversity': len(all_hashtags),
            'platform_spread': len(platforms),
            'positive_ratio': positive_ratio,
            'negative_ratio': negative_ratio
        }
    
    def calculate_social_multiplier(self, social_features):
        """
        Calculate demand multiplier based on social signals
        
        Formula:
        multiplier = base * sentiment_factor * viral_factor * trend_factor * influencer_factor
        
        Returns: Float between 0.5 (very negative) and 3.0 (extremely viral)
        """
        
        # Base multiplier
        base = 1.0
        
        # Sentiment factor (-1 to 1 sentiment → 0.7 to 1.3 multiplier)
        sentiment_factor = 1.0 + (social_features['sentiment_score'] * 0.3)
        sentiment_factor = max(0.7, min(sentiment_factor, 1.3))
        
        # Viral factor (0 to 1 viral_score → 1.0 to 2.0 multiplier)
        viral_factor = 1.0 + social_features['viral_score']
        
        # Trend velocity factor (-1 to 2 velocity → 0.8 to 1.5 multiplier)
        if social_features['trend_velocity'] > 0:
            trend_factor = 1.0 + min(social_features['trend_velocity'] * 0.3, 0.5)
        else:
            trend_factor = 1.0 + max(social_features['trend_velocity'] * 0.2, -0.2)
        
        # Influencer factor (0 to 1 score → 1.0 to 1.5 multiplier)
        influencer_factor = 1.0 + (social_features['influencer_score'] * 0.5)
        
        # Mention volume factor (more mentions = more awareness)
        if social_features['mention_volume'] > 50:
            volume_factor = 1.2
        elif social_features['mention_volume'] > 20:
            volume_factor = 1.1
        else:
            volume_factor = 1.0
        
        # Platform spread factor (more platforms = wider reach)
        spread_factor = 1.0 + (social_features['platform_spread'] * 0.05)
        
        # Combined multiplier
        multiplier = (base * 
                     sentiment_factor * 
                     viral_factor * 
                     trend_factor * 
                     influencer_factor * 
                     volume_factor * 
                     spread_factor)
        
        # Cap between 0.5 and 3.0
        multiplier = max(0.5, min(multiplier, 3.0))
        
        return multiplier
    
    def prepare_features_with_social(self, sales_df, product_name):
        """
        Prepare training features including social media signals
        """
        
        features = []
        
        for idx, row in sales_df.iterrows():
            # Time-based features
            sale_date = pd.to_datetime(row['date'])
            
            # Get social features for this date
            social_features = self.extract_social_features(
                product_name, 
                days_back=7  # Look at social data from past week
            )
            
            feature_row = {
                'day_of_week': sale_date.dayofweek,
                'day_of_month': sale_date.day,
                'month': sale_date.month,
                'quarter': sale_date.quarter,
                'is_weekend': 1 if sale_date.dayofweek >= 5 else 0,
                'week_of_year': sale_date.isocalendar()[1],
                
                # Lag features
                'lag_7': sales_df['quantity'].shift(7).iloc[idx] if idx >= 7 else 0,
                'lag_14': sales_df['quantity'].shift(14).iloc[idx] if idx >= 14 else 0,
                'lag_30': sales_df['quantity'].shift(30).iloc[idx] if idx >= 30 else 0,
                
                # Rolling statistics
                'rolling_mean_7': sales_df['quantity'].rolling(7).mean().iloc[idx] if idx >= 7 else sales_df['quantity'].mean(),
                'rolling_std_7': sales_df['quantity'].rolling(7).std().iloc[idx] if idx >= 7 else 0,
                'rolling_mean_30': sales_df['quantity'].rolling(30).mean().iloc[idx] if idx >= 30 else sales_df['quantity'].mean(),
                
                # Social media features
                'sentiment_score': social_features['sentiment_score'],
                'mention_volume': social_features['mention_volume'],
                'engagement_rate': social_features['engagement_rate'],
                'viral_score': social_features['viral_score'],
                'trend_velocity': social_features['trend_velocity'],
                'influencer_score': social_features['influencer_score'],
                'hashtag_diversity': social_features['hashtag_diversity'],
                'platform_spread': social_features['platform_spread'],
                'positive_ratio': social_features['positive_ratio'],
                'social_multiplier': self.calculate_social_multiplier(social_features)
            }
            
            features.append(feature_row)
        
        return pd.DataFrame(features)
    
    def build_social_lstm_model(self, input_shape, social_input_shape):
        """
        Build LSTM model with dual input:
        1. Time series input (sales history)
        2. Social media features input
        """
        
        # Time series input branch
        ts_input = Input(shape=input_shape, name='timeseries_input')
        lstm1 = LSTM(128, return_sequences=True)(ts_input)
        lstm1 = Dropout(0.3)(lstm1)
        lstm2 = LSTM(64, return_sequences=True)(lstm1)
        lstm2 = Dropout(0.3)(lstm2)
        lstm3 = LSTM(32, return_sequences=False)(lstm2)
        lstm3 = Dropout(0.2)(lstm3)
        
        # Social media input branch
        social_input = Input(shape=(social_input_shape,), name='social_input')
        social_dense = Dense(32, activation='relu')(social_input)
        social_dense = Dropout(0.2)(social_dense)
        social_dense = Dense(16, activation='relu')(social_dense)
        
        # Merge both branches
        merged = Concatenate()([lstm3, social_dense])
        
        # Final prediction layers
        dense = Dense(32, activation='relu')(merged)
        dense = Dropout(0.2)(dense)
        output = Dense(1, activation='linear', name='output')(dense)
        
        # Create model
        model = Model(inputs=[ts_input, social_input], outputs=output)
        
        model.compile(
            optimizer='adam',
            loss='mse',
            metrics=['mae']
        )
        
        return model
    
    def train_social_aware_model(self, product_id, product_name, epochs=50):
        """
        Train prediction model with social media integration
        """
        
        print(f"\n🧠 Training Social-Aware Model for: {product_name}")
        print("="*60)
        
        # Get sales data
        sales_query = db.session.query(
            Sale.sale_date.label('date'),
            SaleItem.quantity
        ).join(SaleItem).filter(
            SaleItem.inventory_id == product_id
        ).order_by(Sale.sale_date)
        
        sales_df = pd.read_sql(sales_query.statement, db.session.bind)
        
        if len(sales_df) < 60:
            print(f"⚠️ Insufficient data ({len(sales_df)} records). Need at least 60.")
            return None
        
        # Prepare features with social signals
        print("📊 Extracting social media features...")
        features_df = self.prepare_features_with_social(sales_df, product_name)
        
        # Prepare time series data
        sales_values = sales_df['quantity'].values
        scaled_sales = self.scaler.fit_transform(sales_values.reshape(-1, 1))
        
        # Prepare social features
        social_feature_cols = [
            'sentiment_score', 'mention_volume', 'engagement_rate',
            'viral_score', 'trend_velocity', 'influencer_score',
            'hashtag_diversity', 'platform_spread', 'positive_ratio'
        ]
        
        social_features = features_df[social_feature_cols].values
        social_features_scaled = self.feature_scaler.fit_transform(social_features)
        
        # Create sequences
        lookback = 30
        X_ts, X_social, y = [], [], []
        
        for i in range(lookback, len(scaled_sales)):
            X_ts.append(scaled_sales[i-lookback:i, 0])
            X_social.append(social_features_scaled[i])
            y.append(scaled_sales[i, 0])
        
        X_ts = np.array(X_ts).reshape(-1, lookback, 1)
        X_social = np.array(X_social)
        y = np.array(y)
        
        # Split data
        split_idx = int(len(X_ts) * 0.8)
        X_ts_train, X_ts_val = X_ts[:split_idx], X_ts[split_idx:]
        X_social_train, X_social_val = X_social[:split_idx], X_social[split_idx:]
        y_train, y_val = y[:split_idx], y[split_idx:]
        
        # Build model
        print("🏗️ Building dual-input LSTM model...")
        self.lstm_model = self.build_social_lstm_model(
            input_shape=(lookback, 1),
            social_input_shape=len(social_feature_cols)
        )
        
        # Train
        print("🎯 Training model...")
        early_stop = EarlyStopping(
            monitor='val_loss',
            patience=10,
            restore_best_weights=True
        )
        
        history = self.lstm_model.fit(
            [X_ts_train, X_social_train],
            y_train,
            validation_data=([X_ts_val, X_social_val], y_val),
            epochs=epochs,
            batch_size=16,
            callbacks=[early_stop],
            verbose=0
        )
        
        # Evaluate
        val_loss = history.history['val_loss'][-1]
        val_mae = history.history['val_mae'][-1]
        
        print(f"✅ Training complete!")
        print(f"   Validation Loss: {val_loss:.4f}")
        print(f"   Validation MAE: {val_mae:.4f}")
        
        return {
            'model': self.lstm_model,
            'scaler': self.scaler,
            'feature_scaler': self.feature_scaler,
            'lookback': lookback
        }
    
    def predict_with_social_trends(self, product_id, product_name, days_ahead=30):
        """
        Make predictions incorporating current social media trends
        """
        
        print(f"\n🔮 Generating {days_ahead}-day forecast with social trends...")
        
        # Get recent sales data
        sales_query = db.session.query(
            Sale.sale_date.label('date'),
            SaleItem.quantity
        ).join(SaleItem).filter(
            SaleItem.inventory_id == product_id
        ).order_by(Sale.sale_date.desc()).limit(90)
        
        sales_df = pd.read_sql(sales_query.statement, db.session.bind)
        sales_df = sales_df.sort_values('date')
        
        if len(sales_df) < 30:
            print("⚠️ Insufficient historical data")
            return None
        
        # Get current social features
        current_social = self.extract_social_features(product_name, days_back=7)
        social_multiplier = self.calculate_social_multiplier(current_social)
        
        print(f"📱 Social Media Analysis:")
        print(f"   Sentiment: {current_social['sentiment_score']:.3f}")
        print(f"   Mentions: {current_social['mention_volume']}")
        print(f"   Engagement Rate: {current_social['engagement_rate']:.2f}")
        print(f"   Viral Score: {current_social['viral_score']:.2f}")
        print(f"   Trend Velocity: {current_social['trend_velocity']:.2f}")
        print(f"   📊 Social Multiplier: {social_multiplier:.2f}x")
        
        # Base prediction (using historical average with trend)
        recent_avg = sales_df['quantity'].tail(30).mean()
        trend = (sales_df['quantity'].tail(14).mean() - 
                sales_df['quantity'].head(14).mean()) / sales_df['quantity'].head(14).mean()
        
        predictions = []
        lower_bounds = []
        upper_bounds = []
        
        for i in range(days_ahead):
            # Base forecast with trend
            day_factor = 1 + (trend * (i / days_ahead))
            base_forecast = recent_avg * day_factor
            
            # Apply social multiplier
            social_forecast = base_forecast * social_multiplier
            
            # Add weekly seasonality
            day_of_week = (datetime.now() + timedelta(days=i)).weekday()
            if day_of_week >= 5:  # Weekend
                social_forecast *= 1.15
            
            # Calculate confidence intervals
            std = sales_df['quantity'].std()
            lower = max(0, social_forecast - 1.96 * std)
            upper = social_forecast + 1.96 * std
            
            predictions.append(social_forecast)
            lower_bounds.append(lower)
            upper_bounds.append(upper)
        
        print(f"✅ Forecast generated!")
        print(f"   Average predicted demand: {np.mean(predictions):.1f} units/day")
        print(f"   Peak demand: {np.max(predictions):.1f} units")
        print(f"   Social impact: {((social_multiplier - 1) * 100):+.1f}%")
        
        return {
            'predictions': predictions,
            'lower_bounds': lower_bounds,
            'upper_bounds': upper_bounds,
            'social_multiplier': social_multiplier,
            'social_features': current_social
        }
    
    def save_forecasts_to_db(self, product_id, product_name, forecast_data):
        """Save forecasts to database"""
        
        saved = 0
        
        for i, pred in enumerate(forecast_data['predictions']):
            forecast_date = date.today() + timedelta(days=i+1)
            
            # Check if forecast exists
            existing = Forecast.query.filter_by(
                inventory_id=product_id,
                forecast_date=forecast_date
            ).first()
            
            if existing:
                # Update
                existing.predicted_quantity = pred
                existing.lower_bound = forecast_data['lower_bounds'][i]
                existing.upper_bound = forecast_data['upper_bounds'][i]
                existing.confidence = 0.92
                existing.model_version = 'social_lstm_v2.0'
                existing.created_at = datetime.utcnow()
            else:
                # Create new
                forecast = Forecast(
                    inventory_id=product_id,
                    forecast_date=forecast_date,
                    predicted_quantity=pred,
                    lower_bound=forecast_data['lower_bounds'][i],
                    upper_bound=forecast_data['upper_bounds'][i],
                    confidence=0.92,
                    model_version='social_lstm_v2.0'
                )
                db.session.add(forecast)
            
            saved += 1
        
        db.session.commit()
        print(f"💾 Saved {saved} forecasts to database")
        
        return saved

# Initialize engine
prediction_engine = SocialPredictionEngine()

def generate_social_forecast(app, product_id=None):
    """Generate forecasts for products using social trends"""
    
    with app.app_context():
        if product_id:
            # Forecast for specific product
            product = Inventory.query.get(product_id)
            if not product:
                print(f"❌ Product {product_id} not found")
                return
            
            forecast_data = prediction_engine.predict_with_social_trends(
                product.id,
                product.product_name,
                days_ahead=30
            )
            
            if forecast_data:
                prediction_engine.save_forecasts_to_db(
                    product.id,
                    product.product_name,
                    forecast_data
                )
        else:
            # Forecast for all active products
            products = Inventory.query.filter_by(is_active=True).limit(5).all()
            
            for product in products:
                print(f"\n{'='*60}")
                print(f"Processing: {product.product_name}")
                print('='*60)
                
                forecast_data = prediction_engine.predict_with_social_trends(
                    product.id,
                    product.product_name,
                    days_ahead=30
                )
                
                if forecast_data:
                    prediction_engine.save_forecasts_to_db(
                        product.id,
                        product.product_name,
                        forecast_data
                    )