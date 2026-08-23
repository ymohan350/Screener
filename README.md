# 🚀 Automated NSE Stock Breakout Scanner

A fully automated, cloud-based stock scanner built for the **National Stock Exchange of India (NSE)**. Powered by Python and GitHub Actions, this tool dynamically scans over 2,500+ pure equities every trading day, identifies technical breakouts using quantitative multi-factor filters, logs historical results into dated CSV archives, and dispatches real-time alerts directly to a Telegram channel.

---

## 📌 Key Features

- **Live Ticker Master Fetching:** Directly retrieves active equities from official NSE archives (`EQUITY_L.csv`), automatically filtering out debt instruments, ETFs, preference shares, and noise to maintain a clean list of standard equities (`EQ` & `BE` series).
- **5-Step Dynamic Breakout Strategy:** Combines Wilder's RSI, adaptive trend filters, institutional volume surges, dynamic lookback windows, and base depth integrity checks.
- **High-Performance Parallel Processing:** Uses Python's `ThreadPoolExecutor` with 10 concurrent threads to download market data via `yfinance` and execute technical calculations for ~2,500 stocks in **under 6 minutes**.
- **Automated Repository Logging:** Auto-creates a `scan_results/` folder at root and commits daily scan logs (`breakout_matches_YYYY-MM-DD.csv`) back to your GitHub repository.
- **Instant Telegram Push Notifications:** Sends formatted Markdown breakout summaries with key price, volume, and consolidation metrics to your phone.
- **100% Serverless & Free:** Runs automatically on GitHub Actions runners every weekday at NSE market close (3:30 PM IST / 10:00 UTC) with zero infrastructure or server costs.

---

## 📐 Breakout Strategy Logic

The engine evaluates every stock against 5 mandatory sequential logic gates:

| # | Condition | Metric / Parameter | Strategy Purpose |
|---|---|---|---|
| **1** | **RSI Momentum Crossover** | RSI(14) > 70 Today <br> RSI(14) <= 70 Yesterday | Identifies stocks entering powerful bullish momentum zones today. |
| **2** | **Adaptive Trend Filter** | Close > SMA(200) (or SMA(50) for IPOs < 200 bars) | Ensures stock is in a macro uptrend while adapting dynamically for young stocks/IPOs. |
| **3** | **Institutional Volume Surge** | Volume > 1.5 * SMA(Volume, 20) <br> Volume >= 100,000 shares | Validates breakout with high institutional interest and liquidity. |
| **4** | **Dynamic Consolidation Window** | Past RSI cross below 70 occurred **40 to 504 trading days ago** | Captures short flag/pennant bases (~2 months) up to long multi-year Cup & Handles (~2 years). |
| **5** | **Base Integrity Check** | Base Drawdown <= 35% <br> (Base High - Base Low) / Base High <= 0.35 | Filters out broken charts, highly volatile speculative pumps, or severe markdown trends. |

---

## 📂 Repository Structure

```text
Screener/
├── .github/
│   └── workflows/
│       └── daily_scanner.yml   # GitHub Actions scheduler & CI/CD workflow
├── scan_results/               # Automated daily CSV archive folder
│   ├── breakout_matches_2026-08-22.csv
│   └── breakout_matches_2026-08-23.csv
├── main_scanner.py             # Core Python scanner, technical engine & Telegram alert logic
└── README.md                   # Repository documentation
```

---

## 🛠️ Environment Setup & Installation

### 1. Repository Prerequisites
Ensure your GitHub repository has write permissions enabled for GitHub Actions:
1. Go to **Settings** -> **Actions** -> **General**.
2. Under **Workflow permissions**, select **Read and write permissions**.
3. Click **Save**.

### 2. Configure Telegram Credentials (GitHub Secrets)
To receive live Telegram alerts, store your credentials securely in GitHub Secrets:

1. Obtain your `TELEGRAM_BOT_TOKEN` from [@BotFather](https://t.me/BotFather) on Telegram.
2. Obtain your numerical `TELEGRAM_CHAT_ID` from [@userinfobot](https://t.me/userinfobot) on Telegram.
3. In your GitHub repository, go to **Settings** -> **Secrets and variables** -> **Actions**.
4. Click **New repository secret** (under *Repository secrets*, not Environment secrets):
   - Name: `TELEGRAM_BOT_TOKEN` | Value: `<Your-Bot-Token>`
   - Name: `TELEGRAM_CHAT_ID` | Value: `<Your-Chat-ID>`

---

## ⚙️ How It Works (Execution Workflow)

```mermaid
graph TD
    A[GitHub Actions Cron / Trigger] -->|Scheduled 3:30 PM IST| B[main_scanner.py]
    B --> C[Fetch Live NSE EQUITY_L.csv]
    C --> D[Filter EQ & BE Series ~2,500 Tickers]
    D --> E[ThreadPoolExecutor - 10 Parallel Workers]
    E --> F[Download Daily OHLCV Data via yfinance]
    F --> G[Evaluate 5-Step Strategy Logic]
    G -->|Breakout Found| H[Collect Candidate Match]
    G -->|No Match| I[Skip]
    H --> J[Save CSV: scan_results/breakout_matches_YYYY-MM-DD.csv]
    J --> K[Auto-Commit & Push CSV to GitHub Repo]
    J --> L[Dispatch Alert via Telegram Bot API]
```

---

## 📊 Sample Output

### Telegram Notification Example
```text
🚀 DYNAMIC BREAKOUT SCANNER (14 MATCHES)
--------------------------------------
• AMANTA | Price: ₹185.4 | RSI: 72.1
  Vol Surge: 2.8x | Base Depth: 18.2%
  Consolidation: 41 bars (since 2026-06-25)

• VOLTAMP | Price: ₹11240.0 | RSI: 74.3
  Vol Surge: 1.9x | Base Depth: 24.5%
  Consolidation: 78 bars (since 2026-05-02)
```

### Generated CSV Structure (`scan_results/breakout_matches_2026-08-23.csv`)
| stock | price | rsi | vol_ratio | gap_bars | past_date | drawdown_pct |
|---|---|---|---|---|---|---|
| AMANTA | 185.40 | 72.10 | 2.8 | 41 | 2026-06-25 | 18.2 |
| VOLTAMP | 11240.00 | 74.30 | 1.9 | 78 | 2026-05-02 | 24.5 |

---

## 🖥️ Running Locally

To run the scanner locally on your machine:

1. **Clone the Repository:**
   ```bash
   git clone https://github.com/ymohan350/Screener.git
   cd Screener
   ```

2. **Install Required Packages:**
   ```bash
   pip install pandas requests yfinance
   ```

3. **Set Environment Variables (Optional for Telegram):**
   - **On Windows (Command Prompt):**
     ```cmd
     set TELEGRAM_BOT_TOKEN=your_token_here
     set TELEGRAM_CHAT_ID=your_chat_id_here
     ```
   - **On Linux/macOS/Git Bash:**
     ```bash
     export TELEGRAM_BOT_TOKEN="your_token_here"
     export TELEGRAM_CHAT_ID="your_chat_id_here"
     ```

4. **Execute the Scanner:**
   ```bash
   python main_scanner.py
   ```

---

## 🤝 Maintenance & Troubleshooting

- **No Telegram Alerts Received?**
  - Verify that `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` are saved under **Repository secrets** (and not *Environment secrets*).
  - Ensure you have tapped **Start** inside your Telegram chat with your bot once.
- **Git Push Authentication Errors?**
  - Standard passwords are disabled for private GitHub repos. Use a **Personal Access Token (PAT)** with `repo` scope when logging in via Git Bash.

---

*Disclaimer: This repository is built strictly for educational and automated technical analysis purposes. It is not financial advice. Always perform your own research before trading.*
