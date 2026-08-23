import os
import requests

# Fetch credentials from GitHub Secrets (passed as environment variables)
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

def test_telegram():
    print("Checking environment variables...")
    if not BOT_TOKEN or not CHAT_ID:
        print("❌ ERROR: TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID environment variable is missing!")
        print("Please check your GitHub Repository Secrets.")
        return

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": "🎉 *GitHub Actions Test Successful!*\n\nYour Telegram Bot is properly configured and connected to your repository secrets. You will now receive live stock breakout alerts here!",
        "parse_mode": "Markdown"
    }

    print("Sending test notification to Telegram...")
    try:
        response = requests.post(url, json=payload, timeout=10)
        if response.status_code == 200:
            print("=" * 50)
            print("✅ SUCCESS: Telegram notification delivered! Check your phone.")
            print("=" * 50)
        else:
            print(f"❌ FAILED (HTTP {response.status_code}): {response.text}")
    except Exception as e:
        print(f"❌ ERROR: {e}")

if __name__ == "__main__":
    test_telegram()
