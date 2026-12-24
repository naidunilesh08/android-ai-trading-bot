import requests
BASE = "https://api.upstox.com"

def _headers(token):
    return {"Accept": "application/json", "Authorization": f"Bearer {token}"}

def get_ltp(token, instrument_keys):
    if not instrument_keys:
        raise ValueError("Provide at least one Upstox instrument key.")
    response = requests.get(f"{BASE}/v3/market-quote/ltp",
        params={"instrument_key": ",".join(instrument_keys)},
        headers=_headers(token), timeout=20)
    response.raise_for_status()
    payload = response.json()
    if payload.get("status") != "success":
        raise RuntimeError(payload)
    return payload.get("data", {})

def get_option_chain(token, instrument_key, expiry):
    response = requests.get(f"{BASE}/v2/option/chain",
        params={"instrument_key": instrument_key, "expiry_date": expiry},
        headers=_headers(token), timeout=20)
    response.raise_for_status()
    payload = response.json()
    if payload.get("status") != "success":
        raise RuntimeError(payload)
    return payload.get("data", [])
