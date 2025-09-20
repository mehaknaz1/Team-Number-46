# frontend/components.py
"""
UI Components for the Inventory Management System
"""

import streamlit as st
import pandas as pd
from typing import List, Dict, Any
from utils.helpers import format_days, is_stock_low


def render_dashboard_header():
    """Render the main dashboard header"""
    st.set_page_config(page_title="Inventory Restock Predictor", layout="wide")
    st.title("📦 Inventory Restock Predictor")
    st.subheader("Smart prediction & alerts for better stock management")


def render_inventory_status(inventory_df: pd.DataFrame, predictor, config: Dict[str, Any]):
    """Render the inventory status section"""
    st.markdown("""
    <div style="
        background: #2d2d2d;
        padding: 1.5rem;
        border-radius: 12px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
        border: 1px solid #404040;
        margin-bottom: 2rem;
        text-align: center;
    ">
        <div style="display: flex; justify-content: center; align-items: center; margin-bottom: 1rem;">
            <h2 style="
                font-family: 'Inter', sans-serif;
                font-weight: 700;
                font-size: 1.75rem;
                color: #ffffff !important;
                margin: 0;
                letter-spacing: -0.01em;
                text-shadow: 0 2px 4px rgba(0, 0, 0, 0.3);
                text-align: center;
            ">📊 Inventory Status</h2>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    col1, col2 = st.columns([3, 1])
    
    with col2:
        if st.button("🔄 Refresh Data", help="Refresh inventory data and predictions", type="secondary"):
            # Show loading state
            with st.spinner("🔄 Refreshing data..."):
                # Force data refresh by updating session state
                st.session_state.data_refresh_key += 1
                st.rerun()
    
    if inventory_df.empty:
        st.warning("No inventory data found.")
        return
    
    display_data = []
    low_stock_items = []
    
    # First pass: collect all inventory data and identify low stock items
    for _, row in inventory_df.iterrows():
        product_id = row['product_id']
        product_name = row['product_name']
        stock = row['current_stock']
        
        days_left = predictor.predict_days_until_stockout(product_id, stock)
        needs_restock = is_stock_low(days_left, config['ALERT_THRESHOLD_DAYS'])
        
        
        # Collect low stock items for consolidated alert
        if needs_restock:
            low_stock_items.append({
                'product_name': product_name,
                'current_stock': stock,
                'days_left': days_left
            })
        
        display_data.append({
            "Product": product_name,
            "Stock": stock,
            "Predicted Days Left": format_days(days_left),
            "Restock Alert": "🔴 Yes" if needs_restock else "🟢 No"
        })
    
    # Send consolidated email alert if there are low stock items
    if low_stock_items:
        try:
            from services.alert_service import EmailService
            email_service = EmailService()
            emails_sent = email_service.send_consolidated_alerts(low_stock_items)
            if emails_sent > 0:
                st.sidebar.success(f"📧 Consolidated alert sent for {len(low_stock_items)} low stock items ({emails_sent} recipients)")
        except Exception as e:
            st.sidebar.error(f"❌ Failed to send consolidated alert: {str(e)}")
    
    st.dataframe(pd.DataFrame(display_data))


def render_sales_form(inventory_df: pd.DataFrame):
    """Render the sales recording form"""
    st.sidebar.header("➕ Record a New Sale")
    
    if inventory_df.empty:
        st.sidebar.warning("No products available. Please add inventory data first.")
        return
    
    with st.sidebar.form("sale_form"):
        product_options = inventory_df['product_id'] + " - " + inventory_df['product_name']
        selected = st.selectbox("Product", product_options)
        
        if selected:
            product_id = selected.split(" - ")[0]
            date = st.date_input("Sale Date")
            units = st.number_input("Units Sold", min_value=1, step=1)
            submit = st.form_submit_button("Add Sale")
            
            if submit:
                from database.db_handler import insert_sale, get_current_stock
                
                # Show loading state for sale processing
                with st.spinner("🔄 Processing sale..."):
                    # Get stock before sale
                    stock_before = get_current_stock(product_id)
                    
                    if stock_before < units:
                        st.error(f"❌ Not enough stock! Available: {stock_before}, Requested: {units}")
                    else:
                        # Record the sale (this will automatically update stock)
                        insert_sale(product_id, date.strftime("%Y-%m-%d"), int(units))
                        # Get stock after sale
                        stock_after = get_current_stock(product_id)
                        
                        st.success(f"✅ Sale recorded! Stock updated: {stock_before} → {stock_after} units.")
                        
                        # Show refreshing state
                        with st.spinner("🔄 Refreshing data..."):
                            # Force data refresh by updating session state
                            st.session_state.data_refresh_key += 1
                            st.rerun()  # Automatically refresh the page to show updated data
        else:
            st.sidebar.warning("Please select a product.")


def render_stock_overview(inventory_df: pd.DataFrame):
    """Render the stock overview chart"""
    if not inventory_df.empty:
        st.subheader("📈 Stock Overview")
        chart_data = inventory_df.set_index("product_name")["current_stock"]
        st.bar_chart(chart_data)


def render_product_filter(inventory_df: pd.DataFrame):
    """Render the product filter sidebar"""
    if not inventory_df.empty:
        st.sidebar.markdown("### 🔍 Filter Products")
        
        # Get unique product names
        product_names = inventory_df["product_name"].tolist()
        
        # Add a "Select All" option
        all_products = ["All Products"] + product_names
        
        # Product filter with search
        selected_filter = st.sidebar.selectbox(
            "Choose products to display:",
            all_products,
            help="Select specific products to filter the view"
        )
        
        # Apply filter
        if selected_filter == "All Products" or not selected_filter:
            # Show all products
            filtered_df = inventory_df
            st.sidebar.info(f"Showing all {len(inventory_df)} products")
        else:
            # Show only selected product
            filtered_df = inventory_df[inventory_df["product_name"] == selected_filter]
            st.sidebar.info(f"Showing 1 product: {selected_filter}")
        
        # Add stock level filter
        st.sidebar.markdown("#### 📊 Stock Level Filter")
        stock_filter = st.sidebar.selectbox(
            "Filter by stock level:",
            ["All Stock Levels", "Out of Stock (0)", "Low Stock (1-5)", "Medium Stock (6-20)", "High Stock (20+)"],
            help="Filter products by their current stock levels"
        )
        
        # Apply stock filter
        if stock_filter == "Out of Stock (0)":
            filtered_df = filtered_df[filtered_df["current_stock"] == 0]
        elif stock_filter == "Low Stock (1-5)":
            filtered_df = filtered_df[(filtered_df["current_stock"] >= 1) & (filtered_df["current_stock"] <= 5)]
        elif stock_filter == "Medium Stock (6-20)":
            filtered_df = filtered_df[(filtered_df["current_stock"] >= 6) & (filtered_df["current_stock"] <= 20)]
        elif stock_filter == "High Stock (20+)":
            filtered_df = filtered_df[filtered_df["current_stock"] > 20]
        # "All Stock Levels" doesn't change the filter
        
        return filtered_df
    return inventory_df


def render_footer():
    """Render the footer"""
    st.markdown("---")
    st.caption("Built by root killerz Team")


