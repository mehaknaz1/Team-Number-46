# config.py

# Alert Settings
ALERT_THRESHOLD_DAYS = 5

# Database Settings
DATABASE_PATH = "inventory.db"

# Email Settings
EMAIL_RECEIVER = "storemanager@example.com"

# SMTP Configuration
SMTP_SETTINGS = {
    'smtp_server': 'smtp.gmail.com',  # Gmail SMTP server
    'smtp_port': 587,                 # TLS port
    'sender_email': 'demoexpress563@gmail.com',               # Your email address
    'sender_password': 'zytm ehml dhou qhtp',            # Your app password (not regular password)
    'sender_name': 'Inventory AI System'
}

# Email Templates
EMAIL_TEMPLATES = {
    'low_stock_subject': '⚠️ Low Stock Alert - {product_name}',
    'low_stock_body': '''
    Dear Store Manager,
    
    This is an automated alert from your Inventory AI System.
    
    Product: {product_name}
    Current Stock: {current_stock}
    Days Remaining: {days_left}
    
    Please consider restocking this item soon to avoid stockouts.
    
    Best regards,
    Inventory AI System
    ''',
    'test_email_subject': 'Inventory AI System - Test Email',
    'test_email_body': '''
    This is a test email from your Inventory AI System.
    
    If you receive this email, your SMTP configuration is working correctly!
    
    Best regards,
    Inventory AI System
    '''
}
