# VoltWatch – Advanced Smart Electricity Dashboard

## Features
- User registration and login (passwords hashed using PBKDF2-HMAC-SHA256)
- Personal home page and profile photo upload
- Edit name/email and change password
- Appliance-wise electricity usage and bill estimation
- Dashboard metrics, appliance chart and bill trend
- Analytics, saved reports and CSV export
- Notifications and budget alerts
- Activity history, settings, help and about pages

## Run locally
1. Install Python 3.10 or newer.
2. Extract this ZIP.
3. Open a terminal in the `VoltWatch_Advanced` folder.
4. Run:
   ```bash
   pip install -r requirements.txt
   streamlit run app.py
   ```

The app creates `voltwatch.db` automatically in the folder where Streamlit is launched.

## Important notes
This is an educational prototype, not a production-ready service. It has no email verification, password reset, rate limiting, HTTPS deployment configuration or account recovery. Do not deploy it publicly with real personal information without a security review.

Consumption is estimated from user-entered appliance wattage, quantity and hours. It is not a live meter reading. Bills use a flat tariff and exclude utility slab rates, fixed charges, taxes and other adjustments. This version does not claim real-time AI anomaly detection or AI forecasting.
