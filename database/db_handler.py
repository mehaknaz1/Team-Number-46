# database/db_handler.py

import sqlite3
import pandas as pd
import os

# Get the absolute path to the database file
DB_NAME = os.path.join(os.path.dirname(__file__), "inventory.db")

def connect_db():
    return sqlite3.connect(DB_NAME)

def create_tables():
    with connect_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS inventory (
                product_id TEXT PRIMARY KEY,
                product_name TEXT,
                current_stock INTEGER,
                category TEXT,
                price REAL,
                supplier TEXT,
                custom_threshold_days INTEGER DEFAULT 5,
                reorder_point INTEGER DEFAULT 10,
                max_stock_level INTEGER DEFAULT 100,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sales (
                sale_id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id TEXT,
                date TEXT,
                units_sold INTEGER
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_email_preferences (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_name TEXT,
                email TEXT,
                alert_threshold_days INTEGER DEFAULT 5,
                low_stock_alerts BOOLEAN DEFAULT 1,
                weekly_reports BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()

def insert_sale(product_id, date, units_sold):
    with connect_db() as conn:
        cursor = conn.cursor()
        
        # Insert the sale record
        cursor.execute("INSERT INTO sales (product_id, date, units_sold) VALUES (?, ?, ?)", 
                      (product_id, date, units_sold))
        
        # Update the inventory stock (decrease by units_sold)
        cursor.execute("UPDATE inventory SET current_stock = current_stock - ?, updated_at = CURRENT_TIMESTAMP WHERE product_id = ?", 
                      (units_sold, product_id))
        
        # Check if stock went negative and set to 0 if it did
        cursor.execute("UPDATE inventory SET current_stock = 0, updated_at = CURRENT_TIMESTAMP WHERE current_stock < 0")
        
        conn.commit()

def get_sales_data():
    with connect_db() as conn:
        df = pd.read_sql_query("SELECT * FROM sales", conn)
    return df

def get_inventory():
    with connect_db() as conn:
        df = pd.read_sql_query("SELECT * FROM inventory ORDER BY product_name", conn)
    return df

def refresh_inventory_data():
    """Force refresh of inventory data from database"""
    return get_inventory()

def refresh_sales_data():
    """Force refresh of sales data from database"""
    return get_sales_data()

def get_current_stock(product_id):
    """Get current stock level for a specific product"""
    with connect_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT current_stock FROM inventory WHERE product_id = ?", (product_id,))
        result = cursor.fetchone()
        return result[0] if result else 0

def update_stock(product_id, new_stock):
    with connect_db() as conn:
        conn.execute("UPDATE inventory SET current_stock = ? WHERE product_id = ?", 
                     (new_stock, product_id))
        conn.commit()

# User Email Preferences Functions
def get_user_email_preferences():
    """Get all user email preferences"""
    with connect_db() as conn:
        df = pd.read_sql_query("SELECT * FROM user_email_preferences", conn)
    return df

def add_user_email_preference(user_name, email, alert_threshold_days=5, 
                            low_stock_alerts=True, weekly_reports=True):
    """Add or update user email preference"""
    with connect_db() as conn:
        cursor = conn.cursor()
        
        # Check if user already exists
        cursor.execute("SELECT user_id FROM user_email_preferences WHERE email = ?", (email,))
        existing_user = cursor.fetchone()
        
        if existing_user:
            # Update existing user
            cursor.execute("""
                UPDATE user_email_preferences 
                SET user_name = ?, alert_threshold_days = ?, low_stock_alerts = ?, 
                    weekly_reports = ?, updated_at = CURRENT_TIMESTAMP
                WHERE email = ?
            """, (user_name, alert_threshold_days, low_stock_alerts, weekly_reports, email))
        else:
            # Insert new user
            cursor.execute("""
                INSERT INTO user_email_preferences 
                (user_name, email, alert_threshold_days, low_stock_alerts, weekly_reports)
                VALUES (?, ?, ?, ?, ?)
            """, (user_name, email, alert_threshold_days, low_stock_alerts, weekly_reports))
        
        conn.commit()

def get_users_for_alerts():
    """Get all users who want to receive low stock alerts"""
    with connect_db() as conn:
        df = pd.read_sql_query("""
            SELECT user_name, email, alert_threshold_days 
            FROM user_email_preferences 
            WHERE low_stock_alerts = 1
        """, conn)
    return df

def delete_user_preference(email):
    """Delete user email preference"""
    with connect_db() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM user_email_preferences WHERE email = ?", (email,))
        conn.commit()

# Batch Update Functions for File Import
def batch_update_inventory(inventory_data: list):
    """
    Batch update inventory from imported data
    
    Args:
        inventory_data: List of dictionaries with inventory data
    """
    with connect_db() as conn:
        cursor = conn.cursor()
        
        updated_count = 0
        inserted_count = 0
        
        for item in inventory_data:
            product_id = item.get('product_id')
            product_name = item.get('product_name')
            current_stock = item.get('current_stock', 0)
            
            if not product_id or not product_name:
                continue
            
            # Check if product exists
            cursor.execute("SELECT product_id FROM inventory WHERE product_id = ?", (product_id,))
            existing = cursor.fetchone()
            
            if existing:
                # Update existing product
                cursor.execute("""
                    UPDATE inventory 
                    SET product_name = ?, current_stock = ?
                    WHERE product_id = ?
                """, (product_name, current_stock, product_id))
                updated_count += 1
            else:
                # Insert new product
                cursor.execute("""
                    INSERT INTO inventory (product_id, product_name, current_stock)
                    VALUES (?, ?, ?)
                """, (product_id, product_name, current_stock))
                inserted_count += 1
        
        conn.commit()
        return {'updated': updated_count, 'inserted': inserted_count}

def batch_insert_sales(sales_data: list):
    """
    Batch insert sales data
    
    Args:
        sales_data: List of dictionaries with sales data
    """
    with connect_db() as conn:
        cursor = conn.cursor()
        
        inserted_count = 0
        
        for sale in sales_data:
            product_id = sale.get('product_id')
            date = sale.get('date')
            units_sold = sale.get('units_sold', 0)
            
            if not product_id or not date or units_sold <= 0:
                continue
            
            # Insert sale record
            cursor.execute("""
                INSERT INTO sales (product_id, date, units_sold)
                VALUES (?, ?, ?)
            """, (product_id, date, units_sold))
            inserted_count += 1
        
        conn.commit()
        return {'inserted': inserted_count}

def clear_inventory_data():
    """Clear all inventory data (for full replacement)"""
    with connect_db() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM inventory")
        conn.commit()

def clear_sales_data():
    """Clear all sales data (for full replacement)"""
    with connect_db() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM sales")
        conn.commit()

def get_inventory_stats():
    """Get inventory statistics"""
    with connect_db() as conn:
        cursor = conn.cursor()
        
        # Total products
        cursor.execute("SELECT COUNT(*) FROM inventory")
        total_products = cursor.fetchone()[0]
        
        # Total stock value
        cursor.execute("SELECT SUM(current_stock * COALESCE(price, 0)) FROM inventory")
        total_stock_value = cursor.fetchone()[0] or 0
        
        # Total stock units
        cursor.execute("SELECT SUM(current_stock) FROM inventory")
        total_stock_units = cursor.fetchone()[0] or 0
        
        # Low stock items (less than reorder point)
        cursor.execute("SELECT COUNT(*) FROM inventory WHERE current_stock <= reorder_point")
        low_stock_items = cursor.fetchone()[0]
        
        # Categories
        cursor.execute("SELECT COUNT(DISTINCT category) FROM inventory WHERE category IS NOT NULL")
        total_categories = cursor.fetchone()[0]
        
        # Out of stock items
        cursor.execute("SELECT COUNT(*) FROM inventory WHERE current_stock = 0")
        out_of_stock = cursor.fetchone()[0]
        
        return {
            'total_products': total_products,
            'total_stock_value': total_stock_value,
            'total_stock_units': total_stock_units,
            'low_stock_items': low_stock_items,
            'out_of_stock': out_of_stock,
            'total_categories': total_categories
        }

# Sales Analysis Functions
def get_sales_analysis(days=30):
    """Get comprehensive sales analysis"""
    with connect_db() as conn:
        # Get sales data for the specified period
        cursor = conn.cursor()
        cursor.execute("""
            SELECT s.*, i.product_name, i.category, i.price
            FROM sales s
            JOIN inventory i ON s.product_id = i.product_id
            WHERE s.date >= date('now', '-{} days')
            ORDER BY s.date DESC
        """.format(days))
        
        sales_data = cursor.fetchall()
        
        # Get daily sales summary
        cursor.execute("""
            SELECT date, SUM(units_sold) as total_units, COUNT(*) as total_transactions
            FROM sales
            WHERE date >= date('now', '-{} days')
            GROUP BY date
            ORDER BY date
        """.format(days))
        
        daily_sales = cursor.fetchall()
        
        # Get top selling products
        cursor.execute("""
            SELECT i.product_name, SUM(s.units_sold) as total_sold, 
                   AVG(s.units_sold) as avg_per_sale, COUNT(*) as total_sales
            FROM sales s
            JOIN inventory i ON s.product_id = i.product_id
            WHERE s.date >= date('now', '-{} days')
            GROUP BY s.product_id, i.product_name
            ORDER BY total_sold DESC
            LIMIT 10
        """.format(days))
        
        top_products = cursor.fetchall()
        
        # Get category performance
        cursor.execute("""
            SELECT i.category, SUM(s.units_sold) as total_sold, 
                   COUNT(DISTINCT s.product_id) as unique_products
            FROM sales s
            JOIN inventory i ON s.product_id = i.product_id
            WHERE s.date >= date('now', '-{} days') AND i.category IS NOT NULL
            GROUP BY i.category
            ORDER BY total_sold DESC
        """.format(days))
        
        category_performance = cursor.fetchall()
        
        return {
            'sales_data': sales_data,
            'daily_sales': daily_sales,
            'top_products': top_products,
            'category_performance': category_performance,
            'analysis_period_days': days
        }

def get_demand_patterns(product_id, days=90):
    """Get demand patterns for a specific product"""
    with connect_db() as conn:
        cursor = conn.cursor()
        
        # Get daily sales for the product
        cursor.execute("""
            SELECT date, SUM(units_sold) as daily_sales
            FROM sales
            WHERE product_id = ? AND date >= date('now', '-{} days')
            GROUP BY date
            ORDER BY date
        """.format(days), (product_id,))
        
        daily_sales = cursor.fetchall()
        
        # Get weekly patterns
        cursor.execute("""
            SELECT strftime('%w', date) as day_of_week, AVG(units_sold) as avg_sales
            FROM sales
            WHERE product_id = ? AND date >= date('now', '-{} days')
            GROUP BY strftime('%w', date)
            ORDER BY day_of_week
        """.format(days), (product_id,))
        
        weekly_patterns = cursor.fetchall()
        
        # Get monthly trends
        cursor.execute("""
            SELECT strftime('%Y-%m', date) as month, SUM(units_sold) as monthly_sales
            FROM sales
            WHERE product_id = ? AND date >= date('now', '-{} days')
            GROUP BY strftime('%Y-%m', date)
            ORDER BY month
        """.format(days), (product_id,))
        
        monthly_trends = cursor.fetchall()
        
        return {
            'daily_sales': daily_sales,
            'weekly_patterns': weekly_patterns,
            'monthly_trends': monthly_trends,
            'product_id': product_id,
            'analysis_period_days': days
        }

def update_product_settings(product_id, custom_threshold_days=None, reorder_point=None, max_stock_level=None):
    """Update product-specific settings"""
    with connect_db() as conn:
        cursor = conn.cursor()
        
        updates = []
        params = []
        
        if custom_threshold_days is not None:
            updates.append("custom_threshold_days = ?")
            params.append(custom_threshold_days)
        
        if reorder_point is not None:
            updates.append("reorder_point = ?")
            params.append(reorder_point)
        
        if max_stock_level is not None:
            updates.append("max_stock_level = ?")
            params.append(max_stock_level)
        
        if updates:
            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(product_id)
            
            query = f"UPDATE inventory SET {', '.join(updates)} WHERE product_id = ?"
            cursor.execute(query, params)
            conn.commit()
            
            return True
        return False

def get_products_needing_reorder():
    """Get products that need reordering based on custom thresholds"""
    with connect_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT product_id, product_name, current_stock, reorder_point, 
                   custom_threshold_days, category
            FROM inventory
            WHERE current_stock <= reorder_point
            ORDER BY current_stock ASC
        """)
        
        return cursor.fetchall()

def get_inventory_valuation():
    """Get inventory valuation by category and total"""
    with connect_db() as conn:
        cursor = conn.cursor()
        
        # Total valuation
        cursor.execute("""
            SELECT SUM(current_stock * COALESCE(price, 0)) as total_value
            FROM inventory
        """)
        total_value = cursor.fetchone()[0] or 0
        
        # Valuation by category
        cursor.execute("""
            SELECT category, SUM(current_stock * COALESCE(price, 0)) as category_value,
                   COUNT(*) as product_count
            FROM inventory
            WHERE category IS NOT NULL
            GROUP BY category
            ORDER BY category_value DESC
        """)
        
        category_valuation = cursor.fetchall()
        
        return {
            'total_value': total_value,
            'category_valuation': category_valuation
        }
