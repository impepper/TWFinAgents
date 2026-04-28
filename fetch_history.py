import yfinance as yf
import json
import datetime
import os
import pandas as pd

ticker = "6261.TWO"
end_date = datetime.datetime.now()
start_date = end_date - datetime.timedelta(days=90)

try:
    data = yf.download(ticker, start=start_date.strftime('%Y-%m-%d'), end=end_date.strftime('%Y-%m-%d'))
    # Handle multi-index columns if they exist
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = [col[0] for col in data.columns]
    
    # Reset index to get Date as a column
    data = data.reset_index()
    # Convert to dictionary
    result = data.tail(60).to_dict(orient='records')

    # Date objects are not JSON serializable
    for row in result:
        if 'Date' in row:
            row['Date'] = row['Date'].strftime('%Y-%m-%d')

    print(json.dumps(result, indent=2))
except Exception as e:
    print(json.dumps({"error": str(e)}))
