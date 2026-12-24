from datetime import datetime, timezone

def new_book(capital):
    return {"initial_capital": float(capital), "cash": float(capital), "open": [], "closed": []}

def propose_trade(book, symbol, segment, side, qty, entry, stop, target, reason):
    if not symbol.strip() or qty < 1 or min(entry, stop, target) <= 0:
        return False, "Enter a valid instrument, quantity and positive prices."
    if side == "BUY" and not stop < entry < target:
        return False, "For BUY, stop-loss < entry < target is required."
    if side == "SELL" and not target < entry < stop:
        return False, "For SELL, target < entry < stop is required."
    risk = abs(entry - stop) * qty
    max_risk = book["initial_capital"] * 0.005
    if risk > max_risk:
        return False, f"Risk ₹{risk:,.2f} exceeds the 0.5% starter limit (₹{max_risk:,.2f})."
    notional = entry * qty
    if notional > book["cash"]:
        return False, "Required notional exceeds available simulated cash."
    return True, {"symbol": symbol.strip(), "segment": segment, "side": side, "qty": qty,
        "entry": entry, "stop": stop, "target": target, "risk": risk,
        "notional": notional, "reason": reason}

def approve_trade(book, proposal):
    if proposal["notional"] > book["cash"]:
        raise ValueError("Insufficient simulated cash.")
    book["cash"] -= proposal["notional"]
    book["open"].append({**proposal, "opened_at": datetime.now(timezone.utc).isoformat()})

def close_trade(book, index, exit_price):
    p = book["open"].pop(index)
    gross = (exit_price - p["entry"]) * p["qty"]
    if p["side"] == "SELL":
        gross = -gross
    book["cash"] += p["notional"] + gross
    book["closed"].append({**p, "exit": exit_price, "gross_pnl": round(gross, 2),
        "closed_at": datetime.now(timezone.utc).isoformat()})
