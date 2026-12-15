import os
import re
import requests
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

CODE_MAP = {
    "rupees": "INR", "rupee": "INR", "inr": "INR", "rs": "INR",
    "dollars": "USD", "dollar": "USD", "usd": "USD", "bucks": "USD",
    "euros": "EUR", "euro": "EUR", "eur": "EUR",
    "pounds": "GBP", "pound": "GBP", "gbp": "GBP",
    "yen": "JPY", "jpy": "JPY",
    "aud": "AUD", "cad": "CAD", "aed": "AED", "dirham": "AED", "dirhams": "AED",
    "sgd": "SGD", "chf": "CHF", "cny": "CNY", "yuan": "CNY",
    "sar": "SAR", "riyal": "SAR", "krw": "KRW", "won": "KRW",
}


def convert_currency(query: str) -> str:
    """
    Takes a query like "convert 50 USD to INR" and calculates live exchange rates.
    """
    api_key = os.getenv("CURRENCY_API_KEY")
    if not api_key:
        return "Currency API Key is not configured on this server, sir."

    q_clean = re.sub(r'([0-9])([a-zA-Z])', r'\1 \2', query.lower())
    q_clean = re.sub(r'[^a-z0-9.\s]', ' ', q_clean)
    words = q_clean.split()
    amount = 1.0

    try:
        num_match = re.search(r'\d+(?:\.\d+)?', q_clean)
        if num_match:
            amount = float(num_match.group(0))

        found_currencies = []
        for w in words:
            if w in CODE_MAP:
                found_currencies.append(CODE_MAP[w])

        if len(found_currencies) >= 2:
            base = found_currencies[0]
            target = found_currencies[1]
        else:
            return "I couldn't identify both the source and target currencies, sir. Try saying something like convert 50 USD to INR."

        url = f"https://api.currencyapi.com/v3/latest?apikey={api_key}&base_currency={base}&currencies={target}"

        response = requests.get(url, timeout=6)
        if response.status_code == 200:
            data = response.json()
            rate = data['data'][target]['value']
            converted = round(amount * rate, 2)
            amt_display = int(amount) if amount.is_integer() else amount
            return f"{amt_display} {base} is equal to {converted} {target}, sir."
        elif response.status_code == 429:
            return "The currency conversion rate limit was reached temporarily, sir."
        else:
            return "The currency exchange server returned an error, sir."

    except Exception as e:
        print(f"Currency API Error: {e}")
        return "I encountered an error calculating the conversion, sir."
