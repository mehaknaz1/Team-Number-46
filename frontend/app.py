# frontend/app.py
"""
Main Streamlit Application for Inventory Management System
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd
from database.db_handler import get_sales_data, get_inventory, create_tables
from models.predictor import StockPredictor
from services.alert_service import send_email_alert
from config import ALERT_THRESHOLD_DAYS, EMAIL_RECEIVER
from frontend.components import (
    render_dashboard_header,
    render_inventory_status,
    render_sales_form,
    render_stock_overview,
    render_product_filter,
    render_footer
)
from frontend.email_management import render_email_settings
from frontend.file_upload import render_file_upload_section
from frontend.analytics_dashboard import render_analytics_dashboard


def main():
    """Main application function"""
    # 1. Initialize UI with professional styling
    st.set_page_config(
        page_title="Inventory Restock Predictor",
        page_icon="📦",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # 2. Professional CSS styling
    st.markdown("""
    <style>
    /* Import Google Fonts */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');
    
    /* Global Typography - Dark Theme */
    .stApp {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        line-height: 1.6;
        background-color: #1a1a1a;
        color: #ffffff;
    }
    
    /* Main Header */
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem 1.5rem;
        border-radius: 16px;
        margin-bottom: 2rem;
        color: white;
        text-align: center;
        box-shadow: 0 8px 32px rgba(102, 126, 234, 0.3);
        border: 1px solid rgba(255, 255, 255, 0.1);
    }
    
    .main-header h1 {
        font-family: 'Inter', sans-serif;
        font-weight: 700;
        font-size: 2.5rem;
        margin: 0 0 0.5rem 0;
        letter-spacing: -0.02em;
        text-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
    }
    
    .main-header p {
        font-family: 'Inter', sans-serif;
        font-weight: 400;
        font-size: 1.1rem;
        margin: 0;
        opacity: 0.9;
        letter-spacing: 0.01em;
    }
    
    /* Metric Cards - Dark Theme */
    .metric-card {
        background: #2d2d2d;
        padding: 1.5rem;
        border-radius: 12px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
        border: 1px solid #404040;
        transition: all 0.3s ease;
        font-family: 'Inter', sans-serif;
        color: #ffffff;
    }
    
    .metric-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 30px rgba(0, 0, 0, 0.4);
        background: #353535;
    }
    
    /* Sidebar Styling - Dark Theme */
    .sidebar .sidebar-content {
        background: linear-gradient(180deg, #2d2d2d 0%, #1a1a1a 100%);
        border-right: 2px solid #404040;
        box-shadow: 2px 0 10px rgba(0, 0, 0, 0.3);
    }
    
    .sidebar .sidebar-content .block-container {
        padding-top: 1rem;
        padding-left: 1rem;
        padding-right: 1rem;
    }
    
    /* Sidebar text color - Dark theme */
    .sidebar h1, .sidebar h2, .sidebar h3, .sidebar h4, .sidebar h5, .sidebar h6 {
        color: #ffffff !important;
        font-weight: 600;
        text-shadow: 0 1px 2px rgba(0, 0, 0, 0.3);
    }
    
    .sidebar p, .sidebar div, .sidebar span {
        color: #e0e0e0 !important;
        font-weight: 400;
    }
    
    .sidebar label {
        color: #e0e0e0 !important;
        font-weight: 600;
        font-size: 0.95rem;
    }
    
    /* Sidebar form elements */
    .sidebar .stSelectbox, .sidebar .stTextInput, .sidebar .stNumberInput {
        margin-bottom: 1rem;
    }
    
    .sidebar .stSelectbox label, .sidebar .stTextInput label, .sidebar .stNumberInput label {
        color: #e0e0e0 !important;
        font-weight: 600;
        font-size: 0.95rem;
    }
    
    /* Sidebar form elements - Dark theme */
    .sidebar .stSelectbox > div > div, .sidebar .stTextInput > div > div, .sidebar .stNumberInput > div > div {
        background: #2d2d2d !important;
        border: 1px solid #404040 !important;
        color: #e0e0e0 !important;
    }
    
    .sidebar .stSelectbox > div > div:focus-within, .sidebar .stTextInput > div > div:focus-within, .sidebar .stNumberInput > div > div:focus-within {
        background: #353535 !important;
        border-color: #667eea !important;
    }
    
    /* Sidebar buttons - Dark theme */
    .sidebar .stButton > button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        font-weight: 600;
        border: none;
        border-radius: 8px;
        padding: 0.5rem 1rem;
        transition: all 0.2s ease;
    }
    
    .sidebar .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
    }
    
    /* Tab Styling - Dark Theme Centered Navigation */
    .stTabs [data-baseweb="tab-list"] {
        gap: 4px;
        background: #2d2d2d;
        padding: 4px;
        border-radius: 12px;
        border: 1px solid #404040;
        display: flex;
        justify-content: center;
        align-items: center;
        width: 100%;
    }
    
    .stTabs [data-baseweb="tab"] {
        height: 56px;
        padding: 0 24px;
        background: transparent;
        border-radius: 8px;
        font-family: 'Inter', sans-serif;
        font-weight: 600;
        font-size: 1rem;
        letter-spacing: 0.01em;
        transition: all 0.2s ease;
        border: none;
        color: #e0e0e0 !important;
        text-align: center;
        display: flex;
        align-items: center;
        justify-content: center;
    }
    
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white !important;
        box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
        transform: translateY(-1px);
        font-weight: 700;
    }
    
    .stTabs [aria-selected="false"]:hover {
        background: rgba(102, 126, 234, 0.2);
        color: #667eea !important;
        font-weight: 600;
    }
    
    /* Content Styling */
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }
    
    /* Headers - Dark Theme */
    h1, h2, h3, h4, h5, h6 {
        font-family: 'Inter', sans-serif;
        font-weight: 600;
        letter-spacing: -0.01em;
        color: #ffffff !important;
        text-shadow: 0 1px 2px rgba(0, 0, 0, 0.3);
    }
    
    h1 {
        font-size: 2.25rem;
        font-weight: 700;
        color: #ffffff !important;
        text-shadow: 0 2px 4px rgba(0, 0, 0, 0.3);
    }
    
    h2 {
        font-size: 1.875rem;
        font-weight: 600;
        color: #ffffff !important;
        text-shadow: 0 1px 3px rgba(0, 0, 0, 0.3);
    }
    
    h3 {
        font-size: 1.5rem;
        font-weight: 600;
        color: #ffffff !important;
        text-shadow: 0 1px 2px rgba(0, 0, 0, 0.3);
    }
    
    /* Text Styling - Dark Theme */
    p, div, span {
        font-family: 'Inter', sans-serif;
        color: #e0e0e0 !important;
        line-height: 1.6;
        font-weight: 400;
    }
    
    /* Ensure all text is visible with dark theme */
    .stApp {
        color: #e0e0e0 !important;
        background-color: #1a1a1a;
    }
    
    .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6 {
        color: #ffffff !important;
        font-weight: 600;
    }
    
    .stApp p, .stApp div, .stApp span {
        color: #e0e0e0 !important;
        font-weight: 400;
    }
    
    /* Enhanced text visibility for all elements - Dark theme */
    .stMarkdown, .stText, .stCaption {
        color: #e0e0e0 !important;
        font-weight: 400;
    }
    
    .stMarkdown h1, .stMarkdown h2, .stMarkdown h3, .stMarkdown h4, .stMarkdown h5, .stMarkdown h6 {
        color: #ffffff !important;
        font-weight: 600;
    }
    
    /* Code and Monospace - Dark Theme */
    code, pre, .stCode {
        font-family: 'JetBrains Mono', 'Fira Code', monospace;
        font-weight: 500;
        background: #2d2d2d;
        border: 1px solid #404040;
        border-radius: 6px;
        padding: 0.25rem 0.5rem;
        color: #e0e0e0;
    }
    
    /* Buttons - Dark Theme */
    .stButton > button {
        font-family: 'Inter', sans-serif;
        font-weight: 500;
        border-radius: 8px;
        transition: all 0.2s ease;
        border: none;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.3);
        background: #2d2d2d;
        color: #e0e0e0;
    }
    
    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.4);
        background: #353535;
    }
    
    /* Primary buttons */
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
    }
    
    .stButton > button[kind="primary"]:hover {
        background: linear-gradient(135deg, #5a6fd8 0%, #6a4190 100%);
    }
    
    /* DataFrames */
    .stDataFrame {
        border-radius: 12px;
        overflow: hidden;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
        border: 1px solid rgba(0, 0, 0, 0.05);
    }
    
    /* Metrics */
    .metric-container {
        background: white;
        padding: 1.5rem;
        border-radius: 12px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
        border: 1px solid rgba(0, 0, 0, 0.05);
        margin-bottom: 1rem;
    }
    
    /* Alerts and Info Boxes */
    .stAlert {
        border-radius: 12px;
        border: none;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
        font-family: 'Inter', sans-serif;
    }
    
    /* Form Elements - Dark Theme */
    .stSelectbox, .stTextInput, .stNumberInput, .stTextArea {
        font-family: 'Inter', sans-serif;
        color: #e0e0e0 !important;
    }
    
    .stSelectbox > div > div, .stTextInput > div > div, .stNumberInput > div > div {
        border-radius: 8px;
        border: 1px solid #404040;
        transition: all 0.2s ease;
        background: #2d2d2d !important;
        color: #e0e0e0 !important;
    }
    
    .stSelectbox > div > div:focus-within, .stTextInput > div > div:focus-within, .stNumberInput > div > div:focus-within {
        border-color: #667eea;
        box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.2);
        background: #353535 !important;
    }
    
    /* Input text color - Dark theme */
    .stTextInput input, .stNumberInput input, .stTextArea textarea {
        color: #e0e0e0 !important;
        background: #2d2d2d !important;
    }
    
    /* Selectbox text - Dark theme */
    .stSelectbox label, .stTextInput label, .stNumberInput label {
        color: #e0e0e0 !important;
        font-weight: 500;
    }
    
    /* Plotly Charts */
    .js-plotly-plot {
        border-radius: 12px;
        overflow: hidden;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
    }
    
    /* Sidebar Elements */
    .sidebar .stSelectbox, .sidebar .stTextInput, .sidebar .stNumberInput {
        margin-bottom: 1rem;
    }
    
    /* Loading Spinner */
    .stSpinner {
        color: #667eea;
    }
    
    /* Success/Error Messages */
    .stSuccess {
        background: linear-gradient(135deg, #10b981 0%, #059669 100%);
        color: white;
        border: none;
        border-radius: 12px;
    }
    
    .stError {
        background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
        color: white;
        border: none;
        border-radius: 12px;
    }
    
    .stWarning {
        background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
        color: white;
        border: none;
        border-radius: 12px;
    }
    
    .stInfo {
        background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
        color: white;
        border: none;
        border-radius: 12px;
    }
    
    /* Custom Scrollbar */
    ::-webkit-scrollbar {
        width: 8px;
    }
    
    ::-webkit-scrollbar-track {
        background: #f1f5f9;
        border-radius: 4px;
    }
    
    ::-webkit-scrollbar-thumb {
        background: #cbd5e1;
        border-radius: 4px;
    }
    
    ::-webkit-scrollbar-thumb:hover {
        background: #94a3b8;
    }
    
    /* DataFrame and Table - Dark Theme */
    .stDataFrame, .stTable {
        font-family: 'Inter', sans-serif;
        color: #e0e0e0 !important;
        background: #2d2d2d !important;
    }
    
    .stDataFrame th, .stTable th {
        background-color: #404040 !important;
        color: #ffffff !important;
        font-weight: 600;
        border-bottom: 2px solid #555555;
    }
    
    .stDataFrame td, .stTable td {
        color: #e0e0e0 !important;
        font-weight: 400;
        border-bottom: 1px solid #404040;
        background: #2d2d2d !important;
    }
    
    .stDataFrame tr:nth-child(even), .stTable tr:nth-child(even) {
        background: #353535 !important;
    }
    
    /* Ensure all Streamlit elements have proper text visibility */
    .stSelectbox > div > div > div, .stTextInput > div > div > input, .stNumberInput > div > div > input {
        color: #1e293b !important;
        font-weight: 400;
    }
    
    .stSelectbox > div > div > div[data-baseweb="select"] {
        color: #1e293b !important;
    }
    
    /* Metric styling */
    .metric-container [data-testid="metric-container"] {
        background: white;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 1rem;
    }
    
    .metric-container [data-testid="metric-container"] > div {
        color: #1e293b !important;
    }
    
    .metric-container [data-testid="metric-container"] label {
        color: #64748b !important;
        font-weight: 500;
    }
    
    .metric-container [data-testid="metric-container"] [data-testid="metric-value"] {
        color: #0f172a !important;
        font-weight: 700;
        font-size: 1.5rem;
    }
    
    .metric-container [data-testid="metric-container"] [data-testid="metric-delta"] {
        color: #059669 !important;
        font-weight: 500;
    }
    
    /* Responsive Design */
    @media (max-width: 768px) {
        .main-header h1 {
            font-size: 2rem;
        }
        
        .main-header p {
            font-size: 1rem;
        }
        
        .stTabs [data-baseweb="tab"] {
            height: 48px;
            padding: 0 16px;
            font-size: 0.9rem;
        }
        
        /* Mobile text adjustments */
        h1 { font-size: 1.75rem !important; }
        h2 { font-size: 1.5rem !important; }
        h3 { font-size: 1.25rem !important; }
    }
    </style>
    """, unsafe_allow_html=True)
    
    # 3. Professional Header
    st.markdown("""
    <div class="main-header">
        <h1>📦 Inventory Restock Predictor</h1>
        <p>Professional Inventory Management with AI-Powered Predictions</p>
    </div>
    """, unsafe_allow_html=True)
    
    # 4. Setup Database and Data
    create_tables()
    
    # Initialize session state for data refresh
    if 'data_refresh_key' not in st.session_state:
        st.session_state.data_refresh_key = 0
    
    # Load data with refresh capability
    # Check if we need to refresh data
    refresh_key = st.session_state.get('data_refresh_key', 0)
    
    # Load data with loading indicator
    with st.spinner("🔄 Loading inventory data..."):
        sales_df = get_sales_data()
        inventory_df = get_inventory()
    
    
    # 5. Navigation Tabs
    tab1, tab2, tab3, tab4 = st.tabs([
        "🏠 Dashboard", 
        "📊 Analytics", 
        "⚙️ Settings", 
        "📁 Data Management"
    ])
    
    with tab1:
        # Main Dashboard Tab
        if inventory_df.empty:
            st.warning("No inventory data found. Please add some products first.")
            st.info("💡 Use the Data Management tab to add products or upload data files.")
            
            # Quick start guide
            st.markdown("### 🚀 Quick Start Guide")
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.markdown("""
                **1. Add Sample Data**
                - Go to Data Management tab
                - Download sample templates
                - Upload your data
                """)
            
            with col2:
                st.markdown("""
                **2. Configure Alerts**
                - Go to Settings tab
                - Set up email preferences
                - Test email configuration
                """)
            
            with col3:
                st.markdown("""
                **3. View Analytics**
                - Go to Analytics tab
                - Monitor sales patterns
                - Track inventory insights
                """)
        else:
            # Initialize Predictor and Configuration
            predictor = StockPredictor(sales_df)
            config = {
                'ALERT_THRESHOLD_DAYS': ALERT_THRESHOLD_DAYS,
                'EMAIL_RECEIVER': EMAIL_RECEIVER
            }
            
            # Main dashboard content
            with st.spinner("📊 Loading dashboard..."):
                # Apply product filter
                filtered_inventory_df = render_product_filter(inventory_df)
                
                # Render components with filtered data
                render_inventory_status(filtered_inventory_df, predictor, config)
                render_stock_overview(filtered_inventory_df)
    
    with tab2:
        # Analytics Tab
        with st.spinner("📈 Loading analytics..."):
            render_analytics_dashboard()
    
    with tab3:
        # Settings Tab
        st.header("⚙️ System Settings")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📧 Email Configuration")
            render_email_settings()
        
        with col2:
            st.subheader("🔧 System Information")
            st.info("""
            **System Status:** ✅ Operational
            **Database:** SQLite
            **AI Model:** Stock Prediction
            **Last Updated:** """ + str(pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S")))
            
            # System metrics
            if not inventory_df.empty:
                stats = {
                    'Total Products': len(inventory_df),
                    'Total Stock Units': inventory_df['current_stock'].sum(),
                    'Categories': inventory_df['category'].nunique() if 'category' in inventory_df.columns else 0
                }
                
                for key, value in stats.items():
                    st.metric(key, value)
    
    with tab4:
        # Data Management Tab
        st.header("📁 Data Management")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📤 Import Data")
            render_file_upload_section()
        
        with col2:
            st.subheader("📊 Current Data Status")
            if not inventory_df.empty:
                st.success(f"✅ {len(inventory_df)} products loaded")
                st.info(f"📦 Total stock: {inventory_df['current_stock'].sum()} units")
                
                if not sales_df.empty:
                    st.info(f"📈 {len(sales_df)} sales records")
                else:
                    st.warning("⚠️ No sales data found")
            else:
                st.warning("⚠️ No inventory data found")
    
    # 6. Sidebar - Sales Form
    if not inventory_df.empty:
        render_sales_form(inventory_df)
    
    # 7. Footer
    render_footer()


if __name__ == "__main__":
    main()