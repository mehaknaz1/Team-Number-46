# frontend/email_management.py
"""
Email Management Components for Inventory AI System
"""

import streamlit as st
import pandas as pd
from database.db_handler import (
    get_user_email_preferences, 
    add_user_email_preference, 
    delete_user_preference
)
from services.alert_service import EmailService


def render_email_settings():
    """Render email settings management interface"""
    st.subheader("📧 Email Alert Settings")
    
    # Email preferences form
    with st.expander("➕ Add/Update Email Alert", expanded=True):
        with st.form("email_preferences_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                user_name = st.text_input("Your Name", placeholder="Enter your name")
                email = st.text_input("Email Address", placeholder="your.email@example.com")
                alert_threshold = st.number_input(
                    "Alert Threshold (Days)", 
                    min_value=1, 
                    max_value=30, 
                    value=5,
                    help="Get alerts when products have this many days or less remaining"
                )
            
            with col2:
                low_stock_alerts = st.checkbox("Low Stock Alerts", value=True, 
                    help="Receive alerts when products are running low")
                weekly_reports = st.checkbox("Weekly Reports", value=True,
                    help="Receive weekly inventory summary reports")
                test_email = st.checkbox("Send Test Email", value=False,
                    help="Send a test email to verify your settings")
            
            submit = st.form_submit_button("Save Email Preferences")
            
            if submit:
                if user_name and email:
                    try:
                        with st.spinner("💾 Saving email preferences..."):
                            add_user_email_preference(
                                user_name, 
                                email, 
                                alert_threshold,
                                low_stock_alerts,
                                weekly_reports
                            )
                        
                        if test_email:
                            with st.spinner("📧 Sending test email..."):
                                email_service = EmailService()
                                success = email_service.send_test_email(email)
                                if success:
                                    st.success(f"✅ Email preferences saved and test email sent to {email}!")
                                else:
                                    st.warning(f"⚠️ Email preferences saved but test email failed. Check your SMTP configuration.")
                        else:
                            st.success(f"✅ Email preferences saved for {user_name}!")
                            
                    except Exception as e:
                        st.error(f"❌ Error saving preferences: {e}")
                else:
                    st.error("❌ Please fill in name and email address.")
    
    # Display current email preferences
    render_email_preferences_list()


def render_email_preferences_list():
    """Render list of current email preferences"""
    st.subheader("📋 Current Email Subscribers")
    
    try:
        with st.spinner("📧 Loading email preferences..."):
            preferences_df = get_user_email_preferences()
        
        if preferences_df.empty:
            st.info("No email preferences set yet. Add your email above to get started!")
        else:
            # Format the dataframe for better display
            display_df = preferences_df.copy()
            display_df['low_stock_alerts'] = display_df['low_stock_alerts'].map({1: '✅ Yes', 0: '❌ No'})
            display_df['weekly_reports'] = display_df['weekly_reports'].map({1: '✅ Yes', 0: '❌ No'})
            display_df['created_at'] = pd.to_datetime(display_df['created_at']).dt.strftime('%Y-%m-%d %H:%M')
            
            # Display the table
            st.dataframe(
                display_df[['user_name', 'email', 'alert_threshold_days', 
                           'low_stock_alerts', 'weekly_reports', 'created_at']],
                use_container_width=True
            )
            
            # Delete functionality
            st.subheader("🗑️ Manage Subscriptions")
            emails_list = preferences_df['email'].tolist()
            email_to_delete = st.selectbox(
                "Select email to remove:", 
                emails_list,
                key="delete_email_select"
            )
            
            if st.button("Remove Email Subscription", type="secondary"):
                if st.session_state.get('confirm_delete', False):
                    with st.spinner("🗑️ Removing email subscription..."):
                        delete_user_preference(email_to_delete)
                    st.success(f"✅ Email subscription for {email_to_delete} removed!")
                    st.session_state.confirm_delete = False
                    st.rerun()
                else:
                    st.session_state.confirm_delete = True
                    st.warning("⚠️ Click again to confirm deletion")
            
            if st.session_state.get('confirm_delete', False):
                st.button("Cancel", on_click=lambda: setattr(st.session_state, 'confirm_delete', False))
    
    except Exception as e:
        st.error(f"❌ Error loading email preferences: {e}")


def render_email_test():
    """Render email testing interface"""
    st.subheader("🧪 Test Email Configuration")
    
    with st.form("test_email_form"):
        test_email = st.text_input("Test Email Address", placeholder="test@example.com")
        send_test = st.form_submit_button("Send Test Email")
        
        if send_test and test_email:
            try:
                email_service = EmailService()
                success = email_service.send_test_email(test_email)
                
                if success:
                    st.success(f"✅ Test email sent successfully to {test_email}!")
                    st.info("📧 Check your inbox (and spam folder) for the test email.")
                else:
                    st.error(f"❌ Failed to send test email. Check your SMTP configuration.")
                    
            except Exception as e:
                st.error(f"❌ Error sending test email: {e}")
    
    # Test consolidated low stock alert
    st.markdown("---")
    st.subheader("🚨 Test Consolidated Alert")
    
    with st.form("test_alert_form"):
        alert_email = st.text_input("Alert Email Address", placeholder="alert@example.com")
        
        col1, col2 = st.columns(2)
        with col1:
            product1 = st.text_input("Product 1", value="Test Product 1")
            stock1 = st.number_input("Stock 1", value=5, min_value=1)
            days1 = st.number_input("Days Left 1", value=3, min_value=1)
        
        with col2:
            product2 = st.text_input("Product 2", value="Test Product 2")
            stock2 = st.number_input("Stock 2", value=2, min_value=1)
            days2 = st.number_input("Days Left 2", value=1, min_value=1)
        
        send_alert = st.form_submit_button("Send Test Consolidated Alert")
        
        if send_alert and alert_email:
            try:
                email_service = EmailService()
                
                # Create test low stock items
                test_items = [
                    {'product_name': product1, 'current_stock': stock1, 'days_left': days1},
                    {'product_name': product2, 'current_stock': stock2, 'days_left': days2}
                ]
                
                success = email_service.send_consolidated_low_stock_alert(
                    alert_email, test_items, "Test User"
                )
                
                if success:
                    st.success(f"✅ Test consolidated alert sent successfully to {alert_email}!")
                    st.info("📧 Check your inbox for the consolidated low stock alert email.")
                    st.write("**Alert includes:**")
                    for item in test_items:
                        urgency = "🔴 CRITICAL" if item['days_left'] <= 2 else "🟡 WARNING"
                        st.write(f"{urgency} {item['product_name']}: {item['current_stock']} units ({item['days_left']} days left)")
                else:
                    st.error(f"❌ Failed to send test alert. Check your SMTP configuration.")
                    
            except Exception as e:
                st.error(f"❌ Error sending test alert: {e}")


def render_smtp_settings():
    """Render SMTP settings information"""
    st.subheader("⚙️ SMTP Configuration")
    
    st.info("""
    **Current SMTP Settings:** (Configured in config.py)
    
    To update your SMTP settings:
    1. Edit the `config.py` file
    2. Update the `SMTP_SETTINGS` dictionary
    3. Restart your application
    
    **For Gmail:**
    - Use an App Password (not your regular password)
    - Go to Google Account → Security → App passwords
    - Generate a password for "Mail"
    
    **For Outlook:**
    - Use your regular email and password
    - Make sure "Less secure app access" is enabled
    """)
    
    # Show current settings (without sensitive data)
    try:
        from config import SMTP_SETTINGS
        st.code(f"""
SMTP Server: {SMTP_SETTINGS.get('smtp_server', 'Not configured')}
SMTP Port: {SMTP_SETTINGS.get('smtp_port', 'Not configured')}
Sender Email: {SMTP_SETTINGS.get('sender_email', 'Not configured')}
Sender Name: {SMTP_SETTINGS.get('sender_name', 'Not configured')}
        """, language='python')
    except ImportError:
        st.error("❌ Could not load SMTP settings from config.py")
    
    # Manual alert trigger
    st.markdown("---")
    st.subheader("🚨 Manual Alert Trigger")
    
    st.info("""
    **Trigger alerts manually** for testing or immediate notification.
    This will send alerts to all users who have opted in for low stock alerts.
    """)
    
    if st.button("📧 Send Alerts to All Users", type="secondary"):
        try:
            from services.alert_service import EmailService
            from database.db_handler import get_inventory, get_users_for_alerts
            from models.predictor import StockPredictor
            from database.db_handler import get_sales_data
            from utils.helpers import is_stock_low
            from config import ALERT_THRESHOLD_DAYS
            
            email_service = EmailService()
            users_df = get_users_for_alerts()
            
            if users_df.empty:
                st.warning("⚠️ No users configured for alerts. Add email preferences first.")
            else:
                # Get inventory and check for low stock items
                inventory_df = get_inventory()
                sales_df = get_sales_data()
                predictor = StockPredictor(sales_df)
                
                low_stock_items = []
                
                for _, row in inventory_df.iterrows():
                    product_id = row['product_id']
                    product_name = row['product_name']
                    stock = row['current_stock']
                    
                    days_left = predictor.predict_days_until_stockout(product_id, stock)
                    needs_restock = is_stock_low(days_left, ALERT_THRESHOLD_DAYS)
                    
                    if needs_restock:
                        low_stock_items.append({
                            'product_name': product_name,
                            'current_stock': stock,
                            'days_left': days_left
                        })
                
                if low_stock_items:
                    emails_sent = email_service.send_consolidated_alerts(low_stock_items)
                    if emails_sent > 0:
                        st.success(f"✅ Sent consolidated alert for {len(low_stock_items)} low stock items to {emails_sent} recipients!")
                        st.write("**Low Stock Items:**")
                        for item in low_stock_items:
                            urgency = "🔴 CRITICAL" if item['days_left'] <= 2 else "🟡 WARNING"
                            st.write(f"{urgency} {item['product_name']}: {item['current_stock']} units ({item['days_left']:.1f} days left)")
                    else:
                        st.warning("⚠️ No alerts sent. Check user email preferences.")
                else:
                    st.info("ℹ️ No low stock items found.")
                    
        except Exception as e:
            st.error(f"❌ Error sending alerts: {str(e)}")


def main():
    """Main email management interface"""
    st.title("📧 Email Management")
    
    tab1, tab2, tab3 = st.tabs(["📧 Email Settings", "🧪 Test Email", "⚙️ SMTP Config"])
    
    with tab1:
        render_email_settings()
    
    with tab2:
        render_email_test()
    
    with tab3:
        render_smtp_settings()


if __name__ == "__main__":
    main()
