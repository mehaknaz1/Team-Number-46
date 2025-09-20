# Inventory AI Management System

A smart inventory management system with AI-powered stock prediction and automated alerts.

## Features

- 📊 Real-time inventory tracking
- 🔮 AI-powered stock prediction
- ⚠️ Automated low-stock alerts
- 📈 Sales trend analysis
- 💾 SQLite database storage
- 🎨 Modern Streamlit UI

## Project Structure

```
inventory ai/
├── frontend/           # Streamlit UI components
│   ├── app.py         # Main application
│   └── components.py  # UI components
├── database/          # Database layer
│   ├── db_handler.py  # Database operations
│   └── inventory.db   # SQLite database
├── models/            # AI/ML models
│   └── predictor.py   # Stock prediction model
├── services/          # Business logic
│   └── alert_service.py # Alert system
├── utils/             # Utility functions
│   └── helpers.py     # Helper functions
├── data/              # Data files
│   └── sales_data.csv # Sample sales data
├── config.py          # Configuration
├── requirements.txt   # Python dependencies
└── README.md          # This file
```

## Installation

1. Clone the repository
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the application:
   ```bash
   streamlit run frontend/app.py
   ```

## Usage

1. **Dashboard**: View inventory status and predictions
2. **Add Sales**: Record new sales transactions
3. **Alerts**: Monitor low-stock notifications
4. **Analytics**: View stock trends and charts

## Configuration

Edit `config.py` to customize:
- Alert thresholds
- Email settings
- Database settings

## Development

The application is built with:
- **Frontend**: Streamlit
- **Backend**: Python
- **Database**: SQLite
- **ML**: scikit-learn
- **Data**: Pandas
