import os
import time
import requests
import pandas as pd
import yfinance as yf
from io import StringIO
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

# --- CONFIGURATION FROM GITHUB SECRETS ---
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# --- DYNAMIC STRATEGY CONSTANTS ---
MIN_GAP_BARS = 40        # ~2 months
MAX_GAP_BARS = 504       # ~2 years
MAX_BASE_DRAWDOWN = 0.35 # Max 35% drawdown during consolidation
MAX_WORKERS = 10         # Concurrent threads


def get_active_nse_tickers():
    """Fetches pure active equity stocks directly from official NSE archives."""
    url = "https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }
    
    print("Fetching live ticker master from official NSE archives...")
    try:
        response = requests.get(url, headers=headers, timeout=15)
        if response.status_code == 200:
            df = pd.read_csv(StringIO(response.text))
            df.columns = df.columns.str.strip()
            
            df['SERIES'] = df['SERIES'].astype(str).str.strip()
            df['SYMBOL'] = df['SYMBOL'].astype(str).str.strip()
            
            equity_df = df[df['SERIES'].isin(['EQ', 'BE'])].copy()
            tickers = (equity_df['SYMBOL'] + '.NS').tolist()
            print(f"Successfully loaded {len(tickers)} clean equity tickers.")
            return tickers
    except Exception as e:
        print(f"Error fetching ticker list: {e}. Falling back to default list.")
        
    return ["RELIANCE.NS", "TCS.NS", "INFY.NS", "TATAMOTORS.NS"]


def compute_rsi(df, period=14):
    """Calculates Wilder's Exponential Moving Average RSI."""
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).ewm(alpha=1/period, adjust=False).mean()
    loss = (-delta.where(delta < 0, 0)).ewm(alpha=1/period, adjust=False).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))


def check_strategy_conditions(df):
    """Evaluates dynamic breakout criteria."""
    if df.empty or len(df) < (MIN_GAP_BARS + 15):
        return False, None

    df['RSI'] = compute_rsi(df)
    df['Vol_SMA20'] = df['Volume'].rolling(window=20).mean()

    if len(df) >= 200:
        df['Trend_MA'] = df['Close'].rolling(window=200).mean()
    else:
        df['Trend_MA'] = df['Close'].rolling(window=50).mean()

    rsi_today = df['RSI'].iloc[-1]
    rsi_yesterday = df['RSI'].iloc[-2]
    crossed_above_today = (rsi_today > 70) and (rsi_yesterday <= 70)

    if not crossed_above_today:
        return False, None

    close_today = df['Close'].iloc[-1]
    trend_ma_today = df['Trend_MA'].iloc[-1]
    vol_today = df['Volume'].iloc[-1]
    vol_sma_today = df['Vol_SMA20'].iloc[-1]

    has_trend = close_today > trend_ma_today
    has_volume_surge = (vol_today > 1.5 * vol_sma_today) and (vol_today >= 100000)

    if not (has_trend and has_volume_surge):
        return False, None

    df['RSI_Cross_Below_70'] = (df['RSI'] < 70) & (df['RSI'].shift(1) >= 70)
    start_lookback = min(len(df) - 2, MAX_GAP_BARS)
    lookback_window = df['RSI_Cross_Below_70'].iloc[-start_lookback : -MIN_GAP_BARS]

    if not lookback_window.any():
        return False, None

    past_cross_dates = lookback_window[lookback_window].index
    last_cross_date = past_cross_dates[-1]
    gap_bars = len(df) - df.index.get_loc(last_cross_date) - 1

    base_data = df['Close'].iloc[-gap_bars:]
    base_high = base_data.max()
    base_low = base_data.min()
    drawdown = (base_high - base_low) / base_high

    if drawdown > MAX_BASE_DRAWDOWN:
        return False, None

    date_str = last_cross_date.strftime('%Y-%m-%d')
    return True, {
        "price": round(close_today, 2),
        "rsi": round(rsi_today, 2),
        "vol_ratio": round(vol_today / vol_sma_today, 1),
        "gap_bars": gap_bars,
        "past_date": date_str,
        "drawdown_pct": round(drawdown * 100, 1)
    }


def analyze_stock(ticker):
    """Downloads daily market data and evaluates scan logic."""
    try:
        df = yf.download(ticker, period="3y", interval="1d", progress=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        is_match, info = check_strategy_conditions(df)
        if is_match:
            stock_name = ticker.replace(".NS", "")
            return {
                "stock": stock_name,
                "price": info["price"],
                "rsi": info["rsi"],
                "vol_ratio": info["vol_ratio"],
                "gap_bars": info["gap_bars"],
                "past_date": info["past_date"],
                "drawdown_pct": info["drawdown_pct"]
            }
    except Exception:
        pass
    return None


def save_results_to_csv(matches):
    """Saves scan results to root directory under 'scan_results' folder."""
    output_dir = "scan_results"
    os.makedirs(output_dir, exist_ok=True)
    
    today_str = datetime.now().strftime("%Y-%m-%d")
    file_path = os.path.join(output_dir, f"breakout_matches_{today_str}.csv")
    
    columns = ["stock", "price", "rsi", "vol_ratio", "gap_bars", "past_date", "drawdown_pct"]
    
    if matches:
        df = pd.DataFrame(matches)[columns]
    else:
        df = pd.DataFrame(columns=columns)
        
    df.to_csv(file_path, index=False)
    print(f"\n📂 Scan results successfully saved to: {file_path}")


def send_telegram_alert(matches):
    """Sends breakout alerts to Telegram."""
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")

    if not bot_token or not chat_id:
        print("❌ Telegram credentials missing in environment. Check GitHub Repository Secrets.")
        return

    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    
    header = f"🚀 *DYNAMIC BREAKOUT SCANNER ({len(matches)} MATCHES)*\n"
    header += "--------------------------------------\n"
    
    body = ""
    for m in matches:
        body += (
            f"• *{m['stock']}* | Price: ₹{m['price']} | RSI: {m['rsi']}\n"
            f"  _Vol Surge:_ {m['vol_ratio']}x | _Base Depth:_ {m['drawdown_pct']}%\n"
            f"  _Consolidation:_ {m['gap_bars']} bars (since {m['past_date']})\n\n"
        )

    payload = {"chat_id": chat_id, "text": header + body, "parse_mode": "Markdown"}

    try:
        res = requests.post(url, json=payload, timeout=10)
        if res.status_code == 200:
            print("✅ Telegram alert sent successfully.")
        else:
            print(f"❌ Telegram API Error: HTTP {res.status_code} - {res.text}")
    except Exception as e:
        print(f"❌ Error sending Telegram alert: {e}")

def main():
    print("=== EXECUTING AUTOMATED NSE BREAKOUT SCANNER ===")
    tickers = get_active_nse_tickers()
    print(f"Scanning {len(tickers)} stocks...")

    matches = []
    start_time = time.time()

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        future_to_ticker = {executor.submit(analyze_stock, ticker): ticker for ticker in tickers}
        for future in as_completed(future_to_ticker):
            result = future.result()
            if result:
                print(f"🔥 BREAKOUT MATCH: {result['stock']} ({result['gap_bars']} bars consolidation)")
                matches.append(result)

    elapsed = round(time.time() - start_time, 2)
    print(f"\nScan completed in {elapsed}s. Found {len(matches)} breakout candidates.")

    # 1. Save results to dated CSV
    save_results_to_csv(matches)

    # 2. Send Telegram notification if matches are found
    if matches:
        send_telegram_alert(matches)


if __name__ == "__main__":
    main()
