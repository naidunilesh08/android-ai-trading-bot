import streamlit as st
import pandas as pd
from datetime import datetime, timezone, date
from core.upstox_data import get_ltp, get_option_chain
from core.paper import new_book, propose_trade, approve_trade, close_trade

st.set_page_config(page_title="AI Trading Assistant", page_icon="📈", layout="centered")
st.markdown("""<style>
.block-container{padding-top:1rem;padding-bottom:2rem;max-width:850px}
[data-testid="stMetric"]{background:#f4f6f9;padding:12px;border-radius:12px}
.stButton button{width:100%;min-height:2.8rem;border-radius:10px}
</style>""", unsafe_allow_html=True)

if "book" not in st.session_state:
    st.session_state.book = new_book(200000)
if "pending" not in st.session_state:
    st.session_state.pending = None

st.title("📈 AI Trading Assistant")
st.caption("Android-first • Upstox read-only market data • Paper trading only")
with st.sidebar:
    st.header("Configuration")
    st.write("Virtual capital: **₹2,00,000**")
    st.write("Execution: **Manual approval**")
    st.write("Live orders: **Disabled**")
    st.info("The Analytics Token is read-only. This app cannot place live orders.")
    st.caption("Add UPSTOX_ANALYTICS_TOKEN in Streamlit app Secrets after deployment.")

try:
    token = st.secrets.get("UPSTOX_ANALYTICS_TOKEN", "")
except Exception:
    token = ""

book = st.session_state.book
equity = book["cash"] + sum(p["entry"] * p["qty"] for p in book["open"])
c1, c2 = st.columns(2)
c1.metric("Available cash", f"₹{book['cash']:,.0f}")
c2.metric("Open paper trades", len(book["open"]))
st.metric("Virtual account value (cost basis)", f"₹{equity:,.0f}")
market, options, approval, portfolio = st.tabs(["Market", "Options", "Trade approval", "Portfolio"])

with market:
    st.subheader("Market snapshot")
    if not token:
        st.warning("Market data is not connected. Add your Upstox Analytics Token in app Secrets.")
    keys_text = st.text_area("Instrument keys (comma-separated)",
        "NSE_INDEX|Nifty 50,NSE_INDEX|Nifty Bank")
    if st.button("Fetch latest quotes"):
        if not token:
            st.error("Missing UPSTOX_ANALYTICS_TOKEN secret.")
        else:
            try:
                data = get_ltp(token, [x.strip() for x in keys_text.split(",") if x.strip()])
                rows = [{"Instrument": v.get("instrument_token", k), "Last price": v.get("last_price"),
                    "Previous close": v.get("cp"), "Volume": v.get("volume")} for k, v in data.items()]
                st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
                st.caption("Snapshot: " + datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"))
            except Exception as e:
                st.error(f"Quote request failed: {e}")

with options:
    st.subheader("Options chain")
    underlying = st.selectbox("Underlying", ["Nifty 50", "Nifty Bank"])
    instrument_key = "NSE_INDEX|Nifty 50" if underlying == "Nifty 50" else "NSE_INDEX|Nifty Bank"
    expiry = st.date_input("Expiry date", value=date.today(), min_value=date.today())
    if st.button("Fetch option chain"):
        if not token:
            st.error("Missing UPSTOX_ANALYTICS_TOKEN secret.")
        else:
            try:
                chain = get_option_chain(token, instrument_key, expiry.isoformat())
                if chain:
                    st.dataframe(pd.json_normalize(chain), use_container_width=True, hide_index=True)
                else:
                    st.info("No option-chain rows returned for this expiry.")
            except Exception as e:
                st.error(f"Option-chain request failed: {e}")
    st.caption("Choose a valid exchange expiry date. Analysis only; no orders can be sent.")

with approval:
    st.subheader("Propose a paper trade")
    with st.form("proposal"):
        symbol = st.text_input("Instrument / contract", "DEMO-INSTRUMENT")
        segment = st.selectbox("Market", ["Indian equity", "Nifty options", "Bank Nifty options"])
        side = st.selectbox("Side", ["BUY", "SELL"])
        a, b = st.columns(2)
        qty = a.number_input("Quantity", min_value=1, value=1, step=1)
        entry = b.number_input("Entry price", min_value=0.05, value=100.0, step=0.05)
        c, d = st.columns(2)
        stop = c.number_input("Stop-loss", min_value=0.05, value=95.0, step=0.05)
        target = d.number_input("Target", min_value=0.05, value=110.0, step=0.05)
        reason = st.text_area("Reason / signal notes", "Manual test proposal; not an AI-generated recommendation.")
        submitted = st.form_submit_button("Validate paper-trade proposal")
    if submitted:
        ok, result = propose_trade(book, symbol, segment, side, int(qty), float(entry),
            float(stop), float(target), reason)
        if ok:
            st.session_state.pending = result
            st.success("Basic checks passed. Review and approve below.")
        else:
            st.error(result)
    if st.session_state.pending:
        st.warning("Approval required — this opens only a simulated position.")
        st.json(st.session_state.pending)
        if st.button("Approve simulated trade"):
            try:
                approve_trade(book, st.session_state.pending)
                st.session_state.pending = None
                st.success("Paper trade opened.")
                st.rerun()
            except Exception as e:
                st.error(str(e))

with portfolio:
    st.subheader("Open positions")
    if book["open"]:
        for i, p in enumerate(book["open"]):
            with st.container(border=True):
                st.write(f"**{p['symbol']}** · {p['side']} · {p['qty']} units")
                st.write(f"Entry ₹{p['entry']:.2f} | SL ₹{p['stop']:.2f} | Target ₹{p['target']:.2f}")
                exit_price = st.number_input("Simulated exit price", min_value=0.05,
                    value=float(p["entry"]), key=f"exit_{i}")
                if st.button("Close paper position", key=f"close_{i}"):
                    close_trade(book, i, float(exit_price))
                    st.rerun()
    else:
        st.info("No open paper positions.")
    st.subheader("Closed trade history")
    if book["closed"]:
        df = pd.DataFrame(book["closed"])
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.download_button("Download trade history CSV", df.to_csv(index=False),
            "paper_trade_history.csv", "text/csv")
    else:
        st.caption("No closed trades yet.")

st.divider()
st.caption("Educational prototype. Verify all prices and contract details. Paper positions are temporary. No live order-placement code is included.")
