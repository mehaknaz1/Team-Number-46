# services/alert_service.py

import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional, Dict, Any
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EmailService:
    """Email service for sending inventory alerts"""
    
    def __init__(self):
        self.smtp_settings = self._load_smtp_settings()
        self.email_templates = self._load_email_templates()
    
    def _load_smtp_settings(self) -> Dict[str, Any]:
        """Load SMTP settings from config"""
        try:
            from config import SMTP_SETTINGS
            return SMTP_SETTINGS
        except ImportError:
            logger.error("Could not import SMTP settings from config")
            return {}
    
    def _load_email_templates(self) -> Dict[str, str]:
        """Load email templates from config"""
        try:
            from config import EMAIL_TEMPLATES
            return EMAIL_TEMPLATES
        except ImportError:
            logger.error("Could not import email templates from config")
            return {}
    
    def _validate_smtp_config(self) -> bool:
        """Validate SMTP configuration"""
        required_fields = ['smtp_server', 'smtp_port', 'sender_email', 'sender_password']
        for field in required_fields:
            if not self.smtp_settings.get(field):
                logger.error(f"Missing SMTP configuration: {field}")
                return False
        return True
    
    def send_email(self, to_email: str, subject: str, body: str, 
                   is_html: bool = False) -> bool:
        """
        Send an email using SMTP
        
        Args:
            to_email: Recipient email address
            subject: Email subject
            body: Email body content
            is_html: Whether the body is HTML format
            
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        if not self._validate_smtp_config():
            logger.error("Invalid SMTP configuration")
            return False
        
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = f"{self.smtp_settings.get('sender_name', 'Inventory AI')} <{self.smtp_settings['sender_email']}>"
            msg['To'] = to_email
            
            # Add body
            if is_html:
                msg.attach(MIMEText(body, 'html'))
            else:
                msg.attach(MIMEText(body, 'plain'))
            
            # Connect to SMTP server
            with smtplib.SMTP(self.smtp_settings['smtp_server'], 
                            self.smtp_settings['smtp_port']) as smtp:
                smtp.starttls()
                smtp.login(self.smtp_settings['sender_email'], 
                          self.smtp_settings['sender_password'])
                smtp.send_message(msg)
            
            logger.info(f"Email sent successfully to {to_email}")
            return True
            
        except smtplib.SMTPAuthenticationError as e:
            logger.error(f"SMTP Authentication failed: {e}")
            logger.error("Please check your email credentials and ensure you're using an App Password for Gmail")
            return False
        except smtplib.SMTPException as e:
            logger.error(f"SMTP error: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error sending email: {e}")
            return False
    
    def send_low_stock_alert(self, to_email: str, product_name: str, 
                           current_stock: int, days_left: int, user_name: str = None) -> bool:
        """
        Send a low stock alert email
        
        Args:
            to_email: Recipient email address
            product_name: Name of the product with low stock
            current_stock: Current stock level
            days_left: Predicted days until stockout
            
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        subject_template = self.email_templates.get('low_stock_subject', 
                                                   '⚠️ Low Stock Alert - {product_name}')
        body_template = self.email_templates.get('low_stock_body', 
                                                'Product {product_name} has {days_left} days left.')
        
        subject = subject_template.format(product_name=product_name)
        body = body_template.format(
            product_name=product_name,
            current_stock=current_stock,
            days_left=days_left
        )
        
        # Add personalization if user name is provided
        if user_name:
            body = f"Dear {user_name},\n\n{body}"
        
        return self.send_email(to_email, subject, body)
    
    def send_test_email(self, to_email: str) -> bool:
        """
        Send a test email to verify SMTP configuration
        
        Args:
            to_email: Recipient email address
            
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        subject = self.email_templates.get('test_email_subject', 
                                         'Inventory AI System - Test Email')
        body = self.email_templates.get('test_email_body', 
                                      'This is a test email.')
        
        return self.send_email(to_email, subject, body)
    
    def send_consolidated_alerts(self, low_stock_items: list) -> int:
        """
        Send consolidated low stock alerts to all users who have opted in
        
        Args:
            low_stock_items: List of dictionaries with low stock product info
            
        Returns:
            int: Number of emails sent successfully
        """
        try:
            from database.db_handler import get_users_for_alerts
            users_df = get_users_for_alerts()
            
            if users_df.empty:
                logger.info("No users configured for alerts")
                return 0
            
            if not low_stock_items:
                logger.info("No low stock items to alert about")
                return 0
            
            emails_sent = 0
            for _, user in users_df.iterrows():
                # Filter items based on user's threshold
                user_items = [
                    item for item in low_stock_items 
                    if item['days_left'] <= user['alert_threshold_days']
                ]
                
                if user_items:
                    success = self.send_consolidated_low_stock_alert(
                        user['email'],
                        user_items,
                        user['user_name']
                    )
                    if success:
                        emails_sent += 1
                        logger.info(f"Consolidated alert sent to {user['email']} for {len(user_items)} items")
                    else:
                        logger.error(f"Failed to send consolidated alert to {user['email']}")
            
            return emails_sent
            
        except Exception as e:
            logger.error(f"Error sending consolidated alerts to users: {e}")
            return 0
    
    def send_consolidated_low_stock_alert(self, to_email: str, low_stock_items: list, user_name: str = None) -> bool:
        """
        Send a consolidated low stock alert email with multiple products
        
        Args:
            to_email: Recipient email address
            low_stock_items: List of low stock items
            user_name: Name of the user
            
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        try:
            # Create consolidated subject
            item_count = len(low_stock_items)
            if item_count == 1:
                subject = f"⚠️ Low Stock Alert - {low_stock_items[0]['product_name']}"
            else:
                subject = f"⚠️ Low Stock Alert - {item_count} Products Need Attention"
            
            # Create consolidated body
            body = self._create_consolidated_email_body(low_stock_items, user_name)
            
            return self.send_email(to_email, subject, body)
            
        except Exception as e:
            logger.error(f"Error sending consolidated alert: {e}")
            return False
    
    def _create_consolidated_email_body(self, low_stock_items: list, user_name: str = None) -> str:
        """Create the body for consolidated email"""
        
        greeting = f"Dear {user_name},\n\n" if user_name else "Dear Store Manager,\n\n"
        
        body = f"""{greeting}This is an automated alert from your Inventory AI System.

The following products are running low on stock and may need restocking soon:

"""
        
        # Add each low stock item
        for item in low_stock_items:
            urgency = "🔴 CRITICAL" if item['days_left'] <= 2 else "🟡 WARNING"
            body += f"{urgency} - {item['product_name']}\n"
            body += f"   Current Stock: {item['current_stock']} units\n"
            body += f"   Days Remaining: {item['days_left']:.1f} days\n\n"
        
        body += f"""Total Items Requiring Attention: {len(low_stock_items)}

Please consider restocking these items soon to avoid stockouts.

Best regards,
Inventory AI System"""
        
        return body


# Legacy function for backward compatibility
def send_email_alert(to_email: str, product_name: str, days_left: int) -> bool:
    """
    Legacy function for sending email alerts
    
    Args:
        to_email: Recipient email address
        product_name: Name of the product with low stock
        days_left: Predicted days until stockout
        
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    email_service = EmailService()
    return email_service.send_low_stock_alert(to_email, product_name, 0, days_left)


# Utility function for testing email configuration
def test_email_configuration(to_email: str) -> bool:
    """
    Test email configuration by sending a test email
    
    Args:
        to_email: Email address to send test email to
        
    Returns:
        bool: True if test email sent successfully, False otherwise
    """
    email_service = EmailService()
    return email_service.send_test_email(to_email)


if __name__ == "__main__":
    # Test the email service
    email_service = EmailService()
    
    # Test with a sample email (replace with your email)
    test_email = "your-email@example.com"
    
    print("Testing email configuration...")
    success = email_service.send_test_email(test_email)
    
    if success:
        print("✅ Email configuration test successful!")
    else:
        print("❌ Email configuration test failed. Please check your settings.")