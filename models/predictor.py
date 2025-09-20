# models/predictor.py

import pandas as pd
import numpy as np
from datetime import datetime

class StockPredictor:
    def __init__(self, sales_data: pd.DataFrame):
        """
        sales_data: DataFrame with columns ['product_id', 'date', 'units_sold']
        """
        self.sales_data = sales_data

    def get_average_daily_sales(self, product_id: str) -> float:
        product_sales = self.sales_data[self.sales_data['product_id'] == product_id]
        if product_sales.empty:
            return 0.0

        product_sales['date'] = pd.to_datetime(product_sales['date'])
        total_units = product_sales['units_sold'].sum()
        num_days = (product_sales['date'].max() - product_sales['date'].min()).days + 1

        return round(total_units / num_days, 2)

    def predict_days_until_stockout(self, product_id: str, current_stock: int) -> float:
        """
        Predict how many days the current stock will last using advanced algorithms
        
        Args:
            product_id: Product identifier
            current_stock: Current stock level
            
        Returns:
            float: Predicted days until stockout
        """
        # If stock is 0, return 0 days immediately
        if current_stock <= 0:
            return 0.0
        
        if self.sales_data.empty:
            return 30.0  # Default fallback
        
        # Get sales data for this product
        product_sales = self.sales_data[self.sales_data['product_id'] == product_id].copy()
        
        if product_sales.empty:
            return 30.0  # Default fallback if no sales data
        
        # Convert date column to datetime
        product_sales['date'] = pd.to_datetime(product_sales['date'])
        
        # Calculate multiple prediction methods
        predictions = []
        
        # Method 1: Simple average
        daily_sales = product_sales.groupby('date')['units_sold'].sum()
        avg_daily_sales = daily_sales.mean()
        if avg_daily_sales > 0:
            predictions.append(current_stock / avg_daily_sales)
        
        # Method 2: Weighted average (recent sales weighted more)
        if len(daily_sales) > 1:
            weights = np.linspace(0.5, 1.0, len(daily_sales))
            weighted_avg = np.average(daily_sales, weights=weights)
            if weighted_avg > 0:
                predictions.append(current_stock / weighted_avg)
        
        # Method 3: Trend analysis
        if len(daily_sales) >= 3:
            # Calculate trend using linear regression
            x = np.arange(len(daily_sales))
            y = daily_sales.values
            slope, intercept = np.polyfit(x, y, 1)
            
            # Use trend-adjusted prediction
            recent_avg = daily_sales.tail(7).mean() if len(daily_sales) >= 7 else daily_sales.mean()
            trend_adjusted = recent_avg + slope * 0.5  # Project trend forward slightly
            if trend_adjusted > 0:
                predictions.append(current_stock / trend_adjusted)
        
        # Method 4: Seasonal adjustment (if enough data)
        if len(daily_sales) >= 14:
            # Calculate day-of-week patterns
            product_sales['day_of_week'] = product_sales['date'].dt.dayofweek
            weekly_pattern = product_sales.groupby('day_of_week')['units_sold'].mean()
            
            # Use current day's pattern
            current_day = pd.Timestamp.now().dayofweek
            if current_day in weekly_pattern.index:
                seasonal_avg = weekly_pattern[current_day]
                if seasonal_avg > 0:
                    predictions.append(current_stock / seasonal_avg)
        
        # Method 5: Moving average with different windows
        for window in [3, 7, 14]:
            if len(daily_sales) >= window:
                moving_avg = daily_sales.tail(window).mean()
                if moving_avg > 0:
                    predictions.append(current_stock / moving_avg)
        
        # Combine predictions using weighted average
        if predictions:
            # Weight recent methods more heavily
            weights = np.linspace(0.5, 1.0, len(predictions))
            final_prediction = np.average(predictions, weights=weights)
            
            # Apply confidence adjustment based on data quality
            confidence = min(1.0, len(daily_sales) / 30)  # More data = higher confidence
            adjusted_prediction = final_prediction * confidence + 30 * (1 - confidence)
            
            return round(max(0, adjusted_prediction), 1)
        
        return 30.0  # Default fallback

    def suggest_restock_quantity(self, product_id: str, target_days: int = 10) -> int:
        avg_sales = self.get_average_daily_sales(product_id)
        return int(avg_sales * target_days)

    def get_demand_forecast(self, product_id: str, days_ahead: int = 30) -> dict:
        """
        Get detailed demand forecast for a product
        
        Args:
            product_id: Product identifier
            days_ahead: Number of days to forecast
            
        Returns:
            dict: Forecast data with confidence intervals
        """
        if self.sales_data.empty:
            return {'forecast': [], 'confidence_low': [], 'confidence_high': []}
        
        product_sales = self.sales_data[self.sales_data['product_id'] == product_id].copy()
        
        if product_sales.empty:
            return {'forecast': [], 'confidence_low': [], 'confidence_high': []}
        
        product_sales['date'] = pd.to_datetime(product_sales['date'])
        daily_sales = product_sales.groupby('date')['units_sold'].sum()
        
        if len(daily_sales) < 7:
            return {'forecast': [], 'confidence_low': [], 'confidence_high': []}
        
        # Calculate base forecast
        base_demand = daily_sales.mean()
        std_demand = daily_sales.std()
        
        # Generate forecast
        forecast = []
        confidence_low = []
        confidence_high = []
        
        for day in range(days_ahead):
            # Add some seasonality (day of week effect)
            day_of_week = (pd.Timestamp.now() + pd.Timedelta(days=day)).dayofweek
            seasonal_factor = 1.0
            
            if len(daily_sales) >= 14:
                weekly_pattern = product_sales.groupby(product_sales['date'].dt.dayofweek)['units_sold'].mean()
                if day_of_week in weekly_pattern.index:
                    seasonal_factor = weekly_pattern[day_of_week] / base_demand
            
            predicted_demand = base_demand * seasonal_factor
            confidence_interval = 1.96 * std_demand  # 95% confidence
            
            forecast.append(predicted_demand)
            confidence_low.append(max(0, predicted_demand - confidence_interval))
            confidence_high.append(predicted_demand + confidence_interval)
        
        return {
            'forecast': forecast,
            'confidence_low': confidence_low,
            'confidence_high': confidence_high,
            'base_demand': base_demand,
            'std_demand': std_demand
        }

    def get_product_insights(self, product_id: str) -> dict:
        """
        Get comprehensive insights for a product
        
        Args:
            product_id: Product identifier
            
        Returns:
            dict: Product insights and metrics
        """
        if self.sales_data.empty:
            return {}
        
        product_sales = self.sales_data[self.sales_data['product_id'] == product_id].copy()
        
        if product_sales.empty:
            return {}
        
        product_sales['date'] = pd.to_datetime(product_sales['date'])
        daily_sales = product_sales.groupby('date')['units_sold'].sum()
        
        insights = {
            'total_sales': product_sales['units_sold'].sum(),
            'total_transactions': len(product_sales),
            'avg_daily_sales': daily_sales.mean(),
            'sales_volatility': daily_sales.std(),
            'best_selling_day': daily_sales.idxmax().strftime('%Y-%m-%d') if not daily_sales.empty else None,
            'worst_selling_day': daily_sales.idxmin().strftime('%Y-%m-%d') if not daily_sales.empty else None,
            'sales_trend': 'increasing' if len(daily_sales) > 1 and daily_sales.iloc[-1] > daily_sales.iloc[0] else 'decreasing',
            'consistency_score': 1 - (daily_sales.std() / max(daily_sales.mean(), 1))  # Lower std = higher consistency
        }
        
        return insights
