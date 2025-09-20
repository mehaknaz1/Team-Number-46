# utils/helpers.py

from datetime import datetime

def format_days(days):
    """
    Format days for display
    
    Args:
        days: Number of days (can be float, int, or inf)
        
    Returns:
        str: Formatted string for display
    """
    if days == float('inf'):
        return "∞"
    elif days <= 0:
        return "0.0 days"
    else:
        return f"{days:.1f} days"

def is_stock_low(days_left, threshold=5):
    """
    Determine if stock is low based on predicted days left
    
    Args:
        days_left: Predicted days until stockout
        threshold: Alert threshold in days
        
    Returns:
        bool: True if stock is low, False otherwise
    """
    # If days_left is 0 or negative, it's definitely low stock
    if days_left <= 0:
        return True
    
    # If days_left is less than or equal to threshold, it's low stock
    return days_left <= threshold
