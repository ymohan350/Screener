import pandas as pd
import requests
from io import StringIO

def test_nse_fetch():
    url = "https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }
    
    print("Testing connection to official NSE master file...")
    try:
        response = requests.get(url, headers=headers, timeout=15)
        print(f"HTTP Response Code: {response.status_code}")
        
        if response.status_code == 200:
            df = pd.read_csv(StringIO(response.text))
            df.columns = df.columns.str.strip()
            
            # Clean and filter strictly for EQ and BE equity series
            df['SERIES'] = df['SERIES'].astype(str).str.strip()
            df['SYMBOL'] = df['SYMBOL'].astype(str).str.strip()
            
            equity_df = df[df['SERIES'].isin(['EQ', 'BE'])].copy()
            equity_df['YAHOO_TICKER'] = equity_df['SYMBOL'] + '.NS'
            
            tickers = equity_df['YAHOO_TICKER'].tolist()
            
            print("=" * 50)
            print(f"SUCCESS: Fetched {len(tickers)} pure active equity stocks!")
            print("First 10 Tickers:", tickers[:10])
            print("Last 5 Tickers (Recent IPOs):", tickers[-5:])
            print("=" * 50)
        else:
            print(f"FAILED: NSE server responded with HTTP {response.status_code}")
            
    except Exception as e:
        print(f"ERROR: {e}")

if __name__ == "__main__":
    test_nse_fetch()
