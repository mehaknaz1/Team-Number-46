#!/usr/bin/env python3
"""
Training Dataset Generator for Inventory AI System

This script creates a comprehensive training dataset for the ML model
with realistic sales patterns, seasonal trends, and various scenarios.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database.db_handler import create_tables, connect_db
import pandas as pd
from datetime import datetime, timedelta
import random
import numpy as np
from sklearn.preprocessing import StandardScaler
import pickle


def generate_realistic_products():
    """Generate realistic product catalog with different categories and behaviors"""
    
    products = [
        # Electronics - High value, moderate sales frequency
        {"product_id": "LAPTOP001", "product_name": "Gaming Laptop", "category": "Electronics", 
         "base_daily_sales": 0.8, "seasonality": 1.2, "price_tier": "High", "initial_stock": 50},
        {"product_id": "LAPTOP002", "product_name": "Business Laptop", "category": "Electronics", 
         "base_daily_sales": 1.2, "seasonality": 1.1, "price_tier": "High", "initial_stock": 45},
        {"product_id": "PHONE001", "product_name": "Smartphone", "category": "Electronics", 
         "base_daily_sales": 2.5, "seasonality": 1.5, "price_tier": "High", "initial_stock": 80},
        {"product_id": "TABLET001", "product_name": "Tablet", "category": "Electronics", 
         "base_daily_sales": 1.5, "seasonality": 1.3, "price_tier": "Medium", "initial_stock": 60},
        {"product_id": "MONITOR001", "product_name": "4K Monitor", "category": "Electronics", 
         "base_daily_sales": 1.0, "seasonality": 1.0, "price_tier": "Medium", "initial_stock": 40},
        
        # Accessories - High frequency, low value
        {"product_id": "MOUSE001", "product_name": "Wireless Mouse", "category": "Accessories", 
         "base_daily_sales": 3.5, "seasonality": 0.9, "price_tier": "Low", "initial_stock": 150},
        {"product_id": "KEYBOARD001", "product_name": "Mechanical Keyboard", "category": "Accessories", 
         "base_daily_sales": 2.8, "seasonality": 0.8, "price_tier": "Medium", "initial_stock": 120},
        {"product_id": "HEADPHONE001", "product_name": "Bluetooth Headphones", "category": "Accessories", 
         "base_daily_sales": 4.2, "seasonality": 1.1, "price_tier": "Medium", "initial_stock": 200},
        {"product_id": "CHARGER001", "product_name": "USB-C Charger", "category": "Accessories", 
         "base_daily_sales": 5.0, "seasonality": 0.8, "price_tier": "Low", "initial_stock": 300},
        {"product_id": "CABLE001", "product_name": "HDMI Cable", "category": "Accessories", 
         "base_daily_sales": 4.5, "seasonality": 0.7, "price_tier": "Low", "initial_stock": 250},
        
        # Clothing - Seasonal patterns
        {"product_id": "SHIRT001", "product_name": "T-Shirt", "category": "Clothing", 
         "base_daily_sales": 8.0, "seasonality": 1.8, "price_tier": "Low", "initial_stock": 400},
        {"product_id": "JACKET001", "product_name": "Winter Jacket", "category": "Clothing", 
         "base_daily_sales": 2.0, "seasonality": 2.5, "price_tier": "High", "initial_stock": 80},
        {"product_id": "SHOES001", "product_name": "Sneakers", "category": "Clothing", 
         "base_daily_sales": 3.5, "seasonality": 1.4, "price_tier": "Medium", "initial_stock": 150},
        
        # Books - Steady sales
        {"product_id": "BOOK001", "product_name": "Programming Book", "category": "Books", 
         "base_daily_sales": 1.8, "seasonality": 1.0, "price_tier": "Medium", "initial_stock": 100},
        {"product_id": "BOOK002", "product_name": "Fiction Novel", "category": "Books", 
         "base_daily_sales": 2.2, "seasonality": 0.9, "price_tier": "Low", "initial_stock": 120},
        
        # Home & Garden - Seasonal
        {"product_id": "LAMP001", "product_name": "LED Lamp", "category": "Home", 
         "base_daily_sales": 1.5, "seasonality": 1.2, "price_tier": "Medium", "initial_stock": 60},
        {"product_id": "VASE001", "product_name": "Decorative Vase", "category": "Home", 
         "base_daily_sales": 0.8, "seasonality": 1.6, "price_tier": "Medium", "initial_stock": 40},
    ]
    
    return products


def calculate_seasonality_factor(date, product):
    """Calculate seasonality factor based on date and product type"""
    month = date.month
    category = product["category"]
    base_seasonality = product["seasonality"]
    
    # Holiday season boost (November-December)
    if month in [11, 12]:
        holiday_boost = 1.5
    elif month in [1, 2]:  # Post-holiday dip
        holiday_boost = 0.7
    else:
        holiday_boost = 1.0
    
    # Category-specific seasonality
    if category == "Clothing":
        if product["product_name"].lower().find("jacket") != -1:
            # Winter clothing peaks in winter
            if month in [11, 12, 1, 2]:
                category_boost = 2.0
            else:
                category_boost = 0.3
        else:
            # Summer clothing peaks in summer
            if month in [6, 7, 8]:
                category_boost = 1.5
            else:
                category_boost = 0.8
    elif category == "Electronics":
        # Electronics peak during holiday season
        if month in [11, 12]:
            category_boost = 1.8
        else:
            category_boost = 1.0
    elif category == "Home":
        # Home items peak in spring/summer
        if month in [3, 4, 5, 6]:
            category_boost = 1.3
        else:
            category_boost = 0.9
    else:
        category_boost = 1.0
    
    return base_seasonality * holiday_boost * category_boost


def generate_sales_with_patterns(products, days=365):
    """Generate realistic sales data with patterns"""
    sales_data = []
    start_date = datetime.now() - timedelta(days=days)
    
    for day in range(days):
        date = start_date + timedelta(days=day)
        date_str = date.strftime("%Y-%m-%d")
        
        # Weekend effect
        is_weekend = date.weekday() >= 5
        weekend_factor = 1.3 if is_weekend else 1.0
        
        # Random events (promotions, etc.)
        promotion_factor = random.choices([0.7, 1.0, 1.5, 2.0], weights=[5, 80, 10, 5])[0]
        
        for product in products:
            # Calculate expected daily sales
            seasonality = calculate_seasonality_factor(date, product)
            expected_sales = product["base_daily_sales"] * seasonality * weekend_factor * promotion_factor
            
            # Add some randomness
            daily_sales = max(0, int(np.random.poisson(expected_sales)))
            
            # Generate individual sales transactions
            for _ in range(daily_sales):
                # Units per sale varies by product type
                if product["category"] == "Accessories":
                    units = random.choices([1, 2, 3, 4], weights=[60, 25, 12, 3])[0]
                elif product["category"] == "Electronics":
                    units = random.choices([1, 2, 3], weights=[80, 15, 5])[0]
                elif product["category"] == "Clothing":
                    units = random.choices([1, 2, 3, 4], weights=[50, 30, 15, 5])[0]
                else:
                    units = random.choices([1, 2, 3], weights=[70, 25, 5])[0]
                
                sales_data.append({
                    "product_id": product["product_id"],
                    "date": date_str,
                    "units_sold": units,
                    "category": product["category"],
                    "price_tier": product["price_tier"]
                })
    
    return sales_data


def calculate_stock_levels(products, sales_data):
    """Calculate realistic stock levels based on sales"""
    sales_df = pd.DataFrame(sales_data)
    
    for product in products:
        product_sales = sales_df[sales_df['product_id'] == product['product_id']]
        
        # Calculate total units sold
        total_sold = product_sales['units_sold'].sum()
        
        # Estimate current stock (initial - sold + some restocking)
        # Add some randomness to make it realistic
        restocking_factor = random.uniform(0.8, 1.2)
        estimated_current = max(0, int(product['initial_stock'] - total_sold + (total_sold * restocking_factor)))
        
        # Ensure minimum stock levels
        if estimated_current < 5:
            estimated_current = random.randint(5, 20)
        
        product['current_stock'] = estimated_current
    
    return products


def create_training_features(sales_df, inventory_df):
    """Create features for machine learning model"""
    
    # Calculate daily sales per product
    daily_sales = sales_df.groupby(['product_id', 'date'])['units_sold'].sum().reset_index()
    daily_sales['date'] = pd.to_datetime(daily_sales['date'])
    
    # Create features
    features = []
    
    for product_id in inventory_df['product_id']:
        product_sales = daily_sales[daily_sales['product_id'] == product_id]
        product_info = inventory_df[inventory_df['product_id'] == product_id].iloc[0]
        
        if len(product_sales) > 0:
            # Calculate various metrics
            avg_daily_sales = product_sales['units_sold'].mean()
            max_daily_sales = product_sales['units_sold'].max()
            sales_std = product_sales['units_sold'].std()
            sales_trend = np.polyfit(range(len(product_sales)), product_sales['units_sold'], 1)[0]
            
            # Calculate days until stockout
            current_stock = product_info['current_stock']
            if avg_daily_sales > 0:
                days_until_stockout = current_stock / avg_daily_sales
            else:
                days_until_stockout = 999  # Never runs out
            
            # Categorize urgency
            if days_until_stockout <= 3:
                urgency = "Critical"
            elif days_until_stockout <= 7:
                urgency = "High"
            elif days_until_stockout <= 14:
                urgency = "Medium"
            else:
                urgency = "Low"
            
            features.append({
                'product_id': product_id,
                'product_name': product_info['product_name'],
                'current_stock': current_stock,
                'avg_daily_sales': avg_daily_sales,
                'max_daily_sales': max_daily_sales,
                'sales_std': sales_std if not pd.isna(sales_std) else 0,
                'sales_trend': sales_trend,
                'days_until_stockout': days_until_stockout,
                'urgency_level': urgency,
                'category': product_info.get('category', 'Unknown')
            })
    
    return pd.DataFrame(features)


def save_training_dataset():
    """Create and save comprehensive training dataset"""
    print("🚀 Creating Training Dataset for Inventory AI")
    print("=" * 50)
    
    try:
        # Generate realistic products
        products = generate_realistic_products()
        print(f"✅ Generated {len(products)} products")
        
        # Generate sales data with patterns
        sales_data = generate_sales_with_patterns(products, days=365)
        print(f"✅ Generated {len(sales_data)} sales records over 365 days")
        
        # Calculate current stock levels
        products = calculate_stock_levels(products, sales_data)
        print("✅ Calculated realistic stock levels")
        
        # Create training features
        sales_df = pd.DataFrame(sales_data)
        inventory_df = pd.DataFrame(products)
        
        training_features = create_training_features(sales_df, inventory_df)
        print(f"✅ Created {len(training_features)} training features")
        
        # Save datasets
        os.makedirs('training_data', exist_ok=True)
        
        # Save raw data
        sales_df.to_csv('training_data/sales_data.csv', index=False)
        inventory_df.to_csv('training_data/inventory_data.csv', index=False)
        training_features.to_csv('training_data/training_features.csv', index=False)
        
        # Save processed data for ML
        with open('training_data/training_dataset.pkl', 'wb') as f:
            pickle.dump({
                'features': training_features,
                'sales_data': sales_df,
                'inventory_data': inventory_df,
                'products': products
            }, f)
        
        print("\n📊 Training Dataset Summary:")
        print("=" * 30)
        print(f"Products: {len(products)}")
        print(f"Sales Records: {len(sales_data):,}")
        print(f"Training Features: {len(training_features)}")
        print(f"Categories: {len(set(p['category'] for p in products))}")
        
        # Show urgency distribution
        urgency_counts = training_features['urgency_level'].value_counts()
        print(f"\n🚨 Urgency Distribution:")
        for level, count in urgency_counts.items():
            print(f"  {level}: {count} products")
        
        # Show top products by sales
        top_sellers = training_features.nlargest(5, 'avg_daily_sales')
        print(f"\n🏆 Top 5 Sellers (by avg daily sales):")
        for _, row in top_sellers.iterrows():
            print(f"  {row['product_name']}: {row['avg_daily_sales']:.2f} units/day")
        
        print(f"\n💾 Files saved to training_data/ directory:")
        print(f"  - sales_data.csv")
        print(f"  - inventory_data.csv") 
        print(f"  - training_features.csv")
        print(f"  - training_dataset.pkl")
        
        return training_features, sales_df, inventory_df
        
    except Exception as e:
        print(f"❌ Error creating training dataset: {e}")
        return None, None, None


def main():
    """Main function"""
    print("🎯 Training Dataset Generator")
    print("This will create a comprehensive dataset for training the ML model.")
    
    # Create training dataset
    training_features, sales_df, inventory_df = save_training_dataset()
    
    if training_features is not None:
        print("\n🎉 Training dataset created successfully!")
        print("\nNext steps:")
        print("1. Use this data to train/improve your prediction model")
        print("2. The dataset includes realistic patterns and seasonality")
        print("3. Features are ready for machine learning algorithms")


if __name__ == "__main__":
    main()
