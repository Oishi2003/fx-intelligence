import requests
from datetime import date, timedelta

def extract(start=None, end=None):
    end = end or date.today().isoformat()
    start = start or (date.today()-timedelta(days=90)).isoformat()
    response = requests.get(f"https://api.frankfurter.dev/v1/{start}..{end}", params={"base":"USD","symbols":"INR,EUR,GBP,JPY"}, timeout=30)
    response.raise_for_status()
    payload = response.json()
    return [{"day": day, "base": payload["base"], "currency": currency, "rate": float(rate)}
            for day, rates in payload["rates"].items() for currency, rate in rates.items()]
