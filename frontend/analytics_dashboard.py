# frontend/analytics_dashboard.py
"""
Professional Analytics Dashboard for Inventory AI System

Provides comprehensive sales analysis, demand patterns, and business insights.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np
from datetime import datetime, timedelta
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db_handler import (
    get_sales_analysis, 
    get_demand_patterns, 
    get_inventory_stats,
    get_inventory_valuation,
    get_products_needing_reorder
)
from models.predictor import StockPredictor
from database.db_handler import get_sales_data, get_inventory


def render_analytics_dashboard():
    """Render the main analytics dashboard"""
    # Professional header with enhanced styling
    st.markdown("""
    <div style="
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem 1.5rem;
        border-radius: 16px;
        margin-bottom: 2rem;
        color: white;
        text-align: center;
        box-shadow: 0 8px 32px rgba(102, 126, 234, 0.3);
        border: 1px solid rgba(255, 255, 255, 0.1);
    ">
        <h1 style="
            font-family: 'Inter', sans-serif;
            font-weight: 700;
            font-size: 2.5rem;
            margin: 0 0 0.5rem 0;
            letter-spacing: -0.02em;
            text-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
            color: white !important;
        ">📊 Analytics Dashboard</h1>
        <p style="
            font-family: 'Inter', sans-serif;
            font-weight: 400;
            font-size: 1.1rem;
            margin: 0;
            opacity: 0.9;
            letter-spacing: 0.01em;
            color: white !important;
        ">Advanced Business Intelligence & Predictive Analytics</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Time period selector
    col1, col2, col3 = st.columns([1, 1, 2])
    with col1:
        analysis_days = st.selectbox("Analysis Period", [7, 30, 90, 180, 365], index=1)
    with col2:
        if st.button("🔄 Refresh Data"):
            # Show loading state
            with st.spinner("🔄 Refreshing analytics data..."):
                # Force data refresh by updating session state
                st.session_state.data_refresh_key += 1
                st.rerun()
    
    # Key Performance Indicators
    render_kpi_metrics(analysis_days)
    
    # Main dashboard tabs
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📈 Sales Analysis", 
        "🎯 Demand Patterns", 
        "📦 Inventory Insights", 
        "⚠️ Alerts & Reorders",
        "💰 Financial Overview"
    ])
    
    with tab1:
        render_sales_analysis_tab(analysis_days)
    
    with tab2:
        render_demand_patterns_tab(analysis_days)
    
    with tab3:
        render_inventory_insights_tab()
    
    with tab4:
        render_alerts_reorders_tab()
    
    with tab5:
        render_financial_overview_tab()


def render_kpi_metrics(analysis_days):
    """Render Key Performance Indicator metrics"""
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
        <h2 style="
            font-family: 'Inter', sans-serif;
            font-weight: 700;
            font-size: 1.75rem;
            color: #ffffff !important;
            margin: 0 0 1.5rem 0;
            letter-spacing: -0.01em;
            text-shadow: 0 2px 4px rgba(0, 0, 0, 0.3);
            text-align: center;
        ">🎯 Key Performance Indicators</h2>
    </div>
    """, unsafe_allow_html=True)
    
    try:
        # Get sales analysis data with loading indicator
        with st.spinner("📊 Loading KPI metrics..."):
            sales_analysis = get_sales_analysis(analysis_days)
            inventory_stats = get_inventory_stats()
            valuation = get_inventory_valuation()
        
        # Calculate KPIs
        total_sales = sum([row[1] for row in sales_analysis['daily_sales']])  # total_units
        total_transactions = sum([row[2] for row in sales_analysis['daily_sales']])  # total_transactions
        avg_daily_sales = total_sales / max(analysis_days, 1)
        
        # Create centered KPI metrics with enhanced styling
        st.markdown("""
        <div style="
            display: flex;
            justify-content: center;
            align-items: center;
            flex-wrap: wrap;
            gap: 1rem;
            margin: 1rem 0;
        ">
        """, unsafe_allow_html=True)
        
        # Create KPI columns with centered layout
        col1, col2, col3, col4, col5 = st.columns(5)
        
        with col1:
            st.markdown("""
            <div style="
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                padding: 1.5rem;
                border-radius: 12px;
                text-align: center;
                color: white;
                box-shadow: 0 4px 20px rgba(102, 126, 234, 0.3);
                margin: 0.5rem;
            ">
                <div style="font-size: 2rem; font-weight: 700; margin-bottom: 0.5rem;">📦</div>
                <div style="font-size: 1.5rem; font-weight: 700; margin-bottom: 0.25rem;">{}</div>
                <div style="font-size: 0.9rem; opacity: 0.9;">Total Products</div>
            </div>
            """.format(inventory_stats['total_products']), unsafe_allow_html=True)
        
        with col2:
            st.markdown("""
            <div style="
                background: linear-gradient(135deg, #10b981 0%, #059669 100%);
                padding: 1.5rem;
                border-radius: 12px;
                text-align: center;
                color: white;
                box-shadow: 0 4px 20px rgba(16, 185, 129, 0.3);
                margin: 0.5rem;
            ">
                <div style="font-size: 2rem; font-weight: 700; margin-bottom: 0.5rem;">💰</div>
                <div style="font-size: 1.5rem; font-weight: 700; margin-bottom: 0.25rem;">${:,.0f}</div>
                <div style="font-size: 0.9rem; opacity: 0.9;">Inventory Value</div>
            </div>
            """.format(valuation['total_value']), unsafe_allow_html=True)
        
        with col3:
            st.markdown("""
            <div style="
                background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
                padding: 1.5rem;
                border-radius: 12px;
                text-align: center;
                color: white;
                box-shadow: 0 4px 20px rgba(59, 130, 246, 0.3);
                margin: 0.5rem;
            ">
                <div style="font-size: 2rem; font-weight: 700; margin-bottom: 0.5rem;">📊</div>
                <div style="font-size: 1.5rem; font-weight: 700; margin-bottom: 0.25rem;">{:,}</div>
                <div style="font-size: 0.9rem; opacity: 0.9;">Total Sales (Units)</div>
                <div style="font-size: 0.8rem; opacity: 0.8; margin-top: 0.25rem;">{:.1f}/day</div>
            </div>
            """.format(total_sales, avg_daily_sales), unsafe_allow_html=True)
        
        with col4:
            st.markdown("""
            <div style="
                background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
                padding: 1.5rem;
                border-radius: 12px;
                text-align: center;
                color: white;
                box-shadow: 0 4px 20px rgba(245, 158, 11, 0.3);
                margin: 0.5rem;
            ">
                <div style="font-size: 2rem; font-weight: 700; margin-bottom: 0.5rem;">🛒</div>
                <div style="font-size: 1.5rem; font-weight: 700; margin-bottom: 0.25rem;">{:,}</div>
                <div style="font-size: 0.9rem; opacity: 0.9;">Total Transactions</div>
                <div style="font-size: 0.8rem; opacity: 0.8; margin-top: 0.25rem;">{:.1f}/day</div>
            </div>
            """.format(total_transactions, total_transactions/max(analysis_days, 1)), unsafe_allow_html=True)
        
        with col5:
            st.markdown("""
            <div style="
                background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
                padding: 1.5rem;
                border-radius: 12px;
                text-align: center;
                color: white;
                box-shadow: 0 4px 20px rgba(239, 68, 68, 0.3);
                margin: 0.5rem;
            ">
                <div style="font-size: 2rem; font-weight: 700; margin-bottom: 0.5rem;">⚠️</div>
                <div style="font-size: 1.5rem; font-weight: 700; margin-bottom: 0.25rem;">{}</div>
                <div style="font-size: 0.9rem; opacity: 0.9;">Low Stock Items</div>
                <div style="font-size: 0.8rem; opacity: 0.8; margin-top: 0.25rem;">{} out of stock</div>
            </div>
            """.format(inventory_stats['low_stock_items'], inventory_stats['out_of_stock']), unsafe_allow_html=True)
        
        st.markdown("</div>", unsafe_allow_html=True)
    
    except Exception as e:
        st.error(f"Error loading KPI metrics: {e}")


def render_sales_analysis_tab(analysis_days):
    """Render sales analysis tab"""
    st.subheader("📈 Sales Performance Analysis")
    
    try:
        sales_analysis = get_sales_analysis(analysis_days)
        
        # Daily Sales Trend
        if sales_analysis['daily_sales']:
            st.write("### 📅 Daily Sales Trend")
            
            daily_df = pd.DataFrame(sales_analysis['daily_sales'], 
                                  columns=['Date', 'Units Sold', 'Transactions'])
            daily_df['Date'] = pd.to_datetime(daily_df['Date'])
            
            # Create dual-axis chart
            fig = make_subplots(specs=[[{"secondary_y": True}]])
            
            fig.add_trace(
                go.Scatter(x=daily_df['Date'], y=daily_df['Units Sold'], 
                          name="Units Sold", line=dict(color='#1f77b4')),
                secondary_y=False,
            )
            
            fig.add_trace(
                go.Scatter(x=daily_df['Date'], y=daily_df['Transactions'], 
                          name="Transactions", line=dict(color='#ff7f0e')),
                secondary_y=True,
            )
            
            fig.update_xaxes(
                title_text="Date",
                title_font=dict(family="Inter", size=12, color="#475569"),
                tickfont=dict(family="Inter", size=10, color="#64748b")
            )
            fig.update_yaxes(
                title_text="Units Sold", 
                secondary_y=False,
                title_font=dict(family="Inter", size=12, color="#475569"),
                tickfont=dict(family="Inter", size=10, color="#64748b")
            )
            fig.update_yaxes(
                title_text="Transactions", 
                secondary_y=True,
                title_font=dict(family="Inter", size=12, color="#475569"),
                tickfont=dict(family="Inter", size=10, color="#64748b")
            )
            fig.update_layout(
                title=dict(
                    text="Daily Sales Performance",
                    font=dict(family="Inter", size=16, color="#1e293b")
                ),
                height=400,
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                font=dict(family="Inter", size=11),
                legend=dict(
                    font=dict(family="Inter", size=11),
                    bgcolor='rgba(255,255,255,0.8)',
                    bordercolor='rgba(0,0,0,0.1)',
                    borderwidth=1
                )
            )
            
            st.plotly_chart(fig, use_container_width=True)
        
        # Top Products and Category Performance
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("### 🏆 Top Selling Products")
            if sales_analysis['top_products']:
                top_products_df = pd.DataFrame(sales_analysis['top_products'],
                                             columns=['Product', 'Total Sold', 'Avg per Sale', 'Total Sales'])
                
                fig = px.bar(top_products_df.head(8), x='Total Sold', y='Product',
                           orientation='h', title="Top 8 Products by Units Sold",
                           color='Total Sold', color_continuous_scale='Blues')
                fig.update_layout(
                    height=400,
                    title_font=dict(family="Inter", size=16, color="#1e293b"),
                    font=dict(family="Inter", size=11),
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)',
                    xaxis=dict(
                        title_font=dict(family="Inter", size=12, color="#475569"),
                        tickfont=dict(family="Inter", size=10, color="#64748b")
                    ),
                    yaxis=dict(
                        title_font=dict(family="Inter", size=12, color="#475569"),
                        tickfont=dict(family="Inter", size=10, color="#64748b")
                    )
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No sales data available for the selected period.")
        
        with col2:
            st.write("### 📊 Category Performance")
            if sales_analysis['category_performance']:
                category_df = pd.DataFrame(sales_analysis['category_performance'],
                                         columns=['Category', 'Total Sold', 'Unique Products'])
                
                fig = px.pie(category_df, values='Total Sold', names='Category',
                           title="Sales Distribution by Category",
                           color_discrete_sequence=px.colors.qualitative.Set3)
                fig.update_layout(
                    height=400,
                    title_font=dict(family="Inter", size=16, color="#1e293b"),
                    font=dict(family="Inter", size=11),
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)',
                    legend=dict(
                        font=dict(family="Inter", size=11),
                        bgcolor='rgba(255,255,255,0.8)',
                        bordercolor='rgba(0,0,0,0.1)',
                        borderwidth=1
                    )
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No category data available.")
        
        # Sales Summary Table
        st.write("### 📋 Sales Summary")
        if sales_analysis['top_products']:
            summary_df = pd.DataFrame(sales_analysis['top_products'],
                                    columns=['Product', 'Total Sold', 'Avg per Sale', 'Total Sales'])
            summary_df['Revenue (Est.)'] = summary_df['Total Sold'] * 50  # Estimated price
            st.dataframe(summary_df, use_container_width=True)
    
    except Exception as e:
        st.error(f"Error loading sales analysis: {e}")


def render_demand_patterns_tab(analysis_days):
    """Render demand patterns analysis tab"""
    st.subheader("🎯 Demand Pattern Analysis")
    
    try:
        # Get inventory for product selection
        inventory_df = get_inventory()
        
        if inventory_df.empty:
            st.warning("No inventory data available.")
            return
        
        # Product selector
        product_options = inventory_df['product_id'] + " - " + inventory_df['product_name']
        selected_product = st.selectbox("Select Product for Analysis", product_options)
        
        if selected_product:
            product_id = selected_product.split(" - ")[0]
            product_name = selected_product.split(" - ")[1]
            
            st.write(f"### 📊 Demand Analysis: {product_name}")
            
            # Get demand patterns
            demand_patterns = get_demand_patterns(product_id, analysis_days)
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Daily sales pattern
                if demand_patterns['daily_sales']:
                    st.write("#### 📅 Daily Sales Pattern")
                    daily_sales_df = pd.DataFrame(demand_patterns['daily_sales'],
                                                columns=['Date', 'Daily Sales'])
                    daily_sales_df['Date'] = pd.to_datetime(daily_sales_df['Date'])
                    
                    fig = px.line(daily_sales_df, x='Date', y='Daily Sales',
                                title=f"Daily Sales for {product_name}")
                    fig.update_layout(height=300)
                    st.plotly_chart(fig, use_container_width=True)
                
                # Weekly patterns
                if demand_patterns['weekly_patterns']:
                    st.write("#### 📅 Weekly Sales Pattern")
                    weekly_df = pd.DataFrame(demand_patterns['weekly_patterns'],
                                           columns=['Day of Week', 'Avg Sales'])
                    days = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
                    weekly_df['Day Name'] = weekly_df['Day of Week'].map(lambda x: days[int(x)])
                    
                    fig = px.bar(weekly_df, x='Day Name', y='Avg Sales',
                               title="Average Sales by Day of Week")
                    fig.update_layout(height=300)
                    st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                # Monthly trends
                if demand_patterns['monthly_trends']:
                    st.write("#### 📈 Monthly Sales Trend")
                    monthly_df = pd.DataFrame(demand_patterns['monthly_trends'],
                                            columns=['Month', 'Monthly Sales'])
                    
                    fig = px.bar(monthly_df, x='Month', y='Monthly Sales',
                               title="Monthly Sales Trend")
                    fig.update_layout(height=300)
                    st.plotly_chart(fig, use_container_width=True)
                
                # Demand statistics
                st.write("#### 📊 Demand Statistics")
                if demand_patterns['daily_sales']:
                    daily_sales = [row[1] for row in demand_patterns['daily_sales']]
                    if daily_sales:
                        avg_daily = np.mean(daily_sales)
                        max_daily = np.max(daily_sales)
                        min_daily = np.min(daily_sales)
                        std_daily = np.std(daily_sales)
                        
                        stats_data = {
                            'Metric': ['Average Daily Sales', 'Maximum Daily Sales', 
                                     'Minimum Daily Sales', 'Standard Deviation'],
                            'Value': [f"{avg_daily:.2f}", f"{max_daily:.2f}", 
                                    f"{min_daily:.2f}", f"{std_daily:.2f}"]
                        }
                        
                        stats_df = pd.DataFrame(stats_data)
                        st.dataframe(stats_df, use_container_width=True)
    
    except Exception as e:
        st.error(f"Error loading demand patterns: {e}")


def render_inventory_insights_tab():
    """Render inventory insights tab"""
    st.subheader("📦 Inventory Insights")
    
    try:
        inventory_df = get_inventory()
        inventory_stats = get_inventory_stats()
        
        if inventory_df.empty:
            st.warning("No inventory data available.")
            return
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Stock level distribution
            st.write("### 📊 Stock Level Distribution")
            
            # Create stock level categories
            inventory_df['Stock Category'] = pd.cut(
                inventory_df['current_stock'],
                bins=[0, 5, 20, 50, 100, float('inf')],
                labels=['Critical (0-5)', 'Low (6-20)', 'Medium (21-50)', 
                       'Good (51-100)', 'High (100+)']
            )
            
            stock_dist = inventory_df['Stock Category'].value_counts()
            
            fig = px.pie(values=stock_dist.values, names=stock_dist.index,
                        title="Stock Level Distribution")
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Category-wise inventory
            st.write("### 📂 Inventory by Category")
            
            if 'category' in inventory_df.columns and inventory_df['category'].notna().any():
                category_stock = inventory_df.groupby('category')['current_stock'].sum().sort_values(ascending=True)
                
                fig = px.bar(x=category_stock.values, y=category_stock.index,
                           orientation='h', title="Stock Levels by Category")
                fig.update_layout(height=400)
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No category information available.")
        
        # Inventory summary table
        st.write("### 📋 Inventory Summary")
        
        # Enhanced inventory table
        display_df = inventory_df.copy()
        if 'price' in display_df.columns:
            display_df['Value'] = display_df['current_stock'] * display_df['price'].fillna(0)
        
        # Add stock status
        display_df['Status'] = display_df['current_stock'].apply(
            lambda x: '🔴 Critical' if x <= 5 else 
                     '🟡 Low' if x <= 20 else 
                     '🟢 Good' if x <= 50 else '🟢 High'
        )
        
        # Select columns to display
        columns_to_show = ['product_name', 'current_stock', 'Status']
        if 'category' in display_df.columns:
            columns_to_show.append('category')
        if 'price' in display_df.columns:
            columns_to_show.extend(['price', 'Value'])
        
        st.dataframe(display_df[columns_to_show], use_container_width=True)
    
    except Exception as e:
        st.error(f"Error loading inventory insights: {e}")


def render_alerts_reorders_tab():
    """Render alerts and reorders tab"""
    st.subheader("⚠️ Alerts & Reorder Management")
    
    try:
        # Get products needing reorder
        reorder_products = get_products_needing_reorder()
        
        if reorder_products:
            st.write("### 🚨 Products Needing Reorder")
            
            reorder_df = pd.DataFrame(reorder_products,
                                    columns=['Product ID', 'Product Name', 'Current Stock', 
                                            'Reorder Point', 'Threshold Days', 'Category'])
            
            # Add urgency level
            reorder_df['Urgency'] = reorder_df['Current Stock'].apply(
                lambda x: '🔴 CRITICAL' if x == 0 else 
                         '🟡 URGENT' if x <= 2 else '🟠 LOW'
            )
            
            # Add suggested reorder quantity
            reorder_df['Suggested Qty'] = reorder_df['Reorder Point'] * 2
            
            st.dataframe(reorder_df, use_container_width=True)
            
            # Reorder summary
            col1, col2, col3 = st.columns(3)
            
            with col1:
                critical_count = len(reorder_df[reorder_df['Current Stock'] == 0])
                st.metric("🔴 Critical (Out of Stock)", critical_count)
            
            with col2:
                urgent_count = len(reorder_df[reorder_df['Current Stock'] <= 2])
                st.metric("🟡 Urgent (≤2 units)", urgent_count)
            
            with col3:
                total_reorder_value = reorder_df['Suggested Qty'].sum() * 50  # Estimated cost
                st.metric("💰 Est. Reorder Value", f"${total_reorder_value:,.2f}")
        
        else:
            st.success("✅ All products are adequately stocked!")
        
        # Custom threshold management
        st.write("### ⚙️ Custom Threshold Management")
        
        inventory_df = get_inventory()
        if not inventory_df.empty:
            # Product selector for threshold management
            product_options = inventory_df['product_id'] + " - " + inventory_df['product_name']
            selected_product = st.selectbox("Select Product to Manage Thresholds", product_options)
            
            if selected_product:
                product_id = selected_product.split(" - ")[0]
                product_info = inventory_df[inventory_df['product_id'] == product_id].iloc[0]
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    current_threshold = st.number_input(
                        "Alert Threshold (Days)", 
                        value=int(product_info.get('custom_threshold_days', 5)),
                        min_value=1, max_value=30
                    )
                
                with col2:
                    reorder_point = st.number_input(
                        "Reorder Point (Units)", 
                        value=int(product_info.get('reorder_point', 10)),
                        min_value=1, max_value=1000
                    )
                
                with col3:
                    max_stock = st.number_input(
                        "Max Stock Level (Units)", 
                        value=int(product_info.get('max_stock_level', 100)),
                        min_value=1, max_value=10000
                    )
                
                if st.button("💾 Update Product Settings"):
                    from database.db_handler import update_product_settings
                    
                    # Show loading state
                    with st.spinner("💾 Updating product settings..."):
                        success = update_product_settings(
                            product_id, current_threshold, reorder_point, max_stock
                        )
                        
                        if success:
                            st.success("✅ Product settings updated successfully!")
                            # Force data refresh by updating session state
                            st.session_state.data_refresh_key += 1
                            st.rerun()
                        else:
                            st.error("❌ Failed to update product settings.")
    
    except Exception as e:
        st.error(f"Error loading alerts and reorders: {e}")


def render_financial_overview_tab():
    """Render financial overview tab"""
    st.subheader("💰 Financial Overview")
    
    try:
        valuation = get_inventory_valuation()
        inventory_stats = get_inventory_stats()
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("### 💵 Inventory Valuation")
            
            # Total valuation
            st.metric(
                label="Total Inventory Value",
                value=f"${valuation['total_value']:,.2f}",
                delta=None
            )
            
            # Category valuation
            if valuation['category_valuation']:
                st.write("#### 📊 Value by Category")
                category_df = pd.DataFrame(valuation['category_valuation'],
                                         columns=['Category', 'Value', 'Product Count'])
                
                fig = px.bar(category_df, x='Category', y='Value',
                           title="Inventory Value by Category")
                fig.update_layout(height=400)
                st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.write("### 📈 Financial Metrics")
            
            # Key financial metrics
            metrics_data = {
                'Metric': [
                    'Total Inventory Value',
                    'Average Product Value',
                    'Total Products',
                    'Products with Price Data'
                ],
                'Value': [
                    f"${valuation['total_value']:,.2f}",
                    f"${valuation['total_value']/max(inventory_stats['total_products'], 1):,.2f}",
                    f"{inventory_stats['total_products']:,}",
                    f"{len([x for x in get_inventory()['price'] if pd.notna(x)])}"
                ]
            }
            
            metrics_df = pd.DataFrame(metrics_data)
            st.dataframe(metrics_df, use_container_width=True)
            
            # Inventory turnover insights
            st.write("#### 🔄 Inventory Insights")
            st.info(f"""
            **Inventory Health:**
            - Total Value: ${valuation['total_value']:,.2f}
            - Average Product Value: ${valuation['total_value']/max(inventory_stats['total_products'], 1):,.2f}
            - Low Stock Items: {inventory_stats['low_stock_items']} ({inventory_stats['low_stock_items']/max(inventory_stats['total_products'], 1)*100:.1f}%)
            - Out of Stock: {inventory_stats['out_of_stock']} ({inventory_stats['out_of_stock']/max(inventory_stats['total_products'], 1)*100:.1f}%)
            """)
    
    except Exception as e:
        st.error(f"Error loading financial overview: {e}")


def main():
    """Main analytics dashboard function"""
    render_analytics_dashboard()


if __name__ == "__main__":
    main()
