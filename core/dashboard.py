# dashboard.py -- CryptoMind Streamlit Trading Dashboard
# Part of the CryptoMind open source project
# https://github.com/[to be added]
# Run with: streamlit run core/dashboard.py

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import ccxt
import json
from datetime import datetime
from config import (
    BINANCE_API_KEY, BINANCE_SECRET_KEY, TRADING_CAPITAL,
    CURRENCY_SYMBOL, EFFECTIVE_TAX_RATE, TDS_RATE, GST_ON_FEES_RATE,
)
from knowledge_brain import get_stats
from performance_review import get_recovery_factor, get_expectancy

# ── DAILY SUMMARY (callable from scheduler) ──
def daily_summary():
    """
    Sends a portfolio summary to Telegram.
    Callable standalone — does not require Streamlit to be running.
    """
    try:
        from trade_logger import get_portfolio_stats, _load
        from telegram_bot import send_message

        stats     = get_portfolio_stats()
        open_file = "logs/open_trades.json"
        open_trades = []
        if os.path.exists(open_file):
            import json as _json
            with open(open_file) as f:
                open_trades = _json.load(f)

        if stats:
            msg = (
                f"\U0001f4ca <b>CryptoMind Daily Summary</b>\n"
                f"{datetime.now():%d %b %Y, %I:%M %p}\n\n"
                f"Total trades:  {stats['total_trades']}\n"
                f"Win rate:      {stats['win_rate']}%\n"
                f"Total P&L:     {CURRENCY_SYMBOL}{stats['total_pnl_rs']:+,.0f}\n"
                f"Open trades:   {len(open_trades)}\n\n"
                f"Current capital: {CURRENCY_SYMBOL}{TRADING_CAPITAL + stats['total_pnl_rs']:,.0f}"
            )
        else:
            msg = (
                f"\U0001f4ca <b>CryptoMind Daily Summary</b>\n"
                f"{datetime.now():%d %b %Y, %I:%M %p}\n\n"
                f"No completed trades yet.\n"
                f"Open trades: {len(open_trades)}"
            )
        send_message(msg)
    except Exception as e:
        print(f"[daily_summary] Error: {e}")


# ── PAGE SETUP ───────────────────────────────
st.set_page_config(
    page_title="CryptoMind Dashboard",
    page_icon="U0001F916",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── BINANCE CONNECTION ───────────────────────
@st.cache_resource
def get_exchange():
    return ccxt.binance({"apiKey":BINANCE_API_KEY,"secret":BINANCE_SECRET_KEY,"enableRateLimit":True})

# ── FETCH CANDLE DATA ────────────────────────
@st.cache_data(ttl=300)  # Cache for 5 minutes
def fetch_candles(symbol, timeframe="4h", limit=60):
    exchange = get_exchange()
    candles = exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
    df = pd.DataFrame(candles, columns=["timestamp","open","high","low","close","volume"])
    df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
    return df

# ── PLOTLY CANDLESTICK CHART ─────────────────
def make_candle_chart(symbol):
    """Creates an interactive Plotly candlestick chart"""
    df = fetch_candles(symbol)
    fig = go.Figure()
    # Candlestick trace
    fig.add_trace(go.Candlestick(
        x=df["timestamp"],
        open=df["open"],
        high=df["high"],
        low=df["low"],
        close=df["close"],
        name=symbol,
        increasing_line_color="#26A69A",
        decreasing_line_color="#EF5350"
    ))
    # EMA 20 line
    df["ema20"] = df["close"].ewm(span=20).mean()
    fig.add_trace(go.Scatter(x=df["timestamp"], y=df["ema20"], name="EMA 20", line=dict(color="orange", width=1)))
    # EMA 50 line
    df["ema50"] = df["close"].ewm(span=50).mean()
    fig.add_trace(go.Scatter(x=df["timestamp"], y=df["ema50"], name="EMA 50", line=dict(color="blue", width=1)))
    fig.update_layout(
        title=f"{symbol} — 4H Chart",
        xaxis_rangeslider_visible=False,
        plot_bgcolor="#1E1E1E",
        paper_bgcolor="#1E1E1E",
        font_color="white",
        height=450
    )
    return fig

# ── SIDEBAR ─────────────────────────────────
with st.sidebar:
    st.title("U0001F916 CryptoMind")
    st.caption("Open Source AI Trading Agent")
    st.divider()
    st.metric("Trading Capital", f"{CURRENCY_SYMBOL}{TRADING_CAPITAL:,.0f}")
    st.metric("Knowledge Base", get_stats())
    st.metric("Last Updated", datetime.now().strftime("%H:%M"))
    st.divider()
    selected_coin = st.selectbox(
        "Chart Coin",
        ["BTC/USDT","ETH/USDT","SOL/USDT","BNB/USDT","XRP/USDT"]
    )
    st.divider()
    if st.button("U0001F504 Refresh Data"):
        st.cache_data.clear()
        st.rerun()

# ── MAIN TABS ────────────────────────────────
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "U0001F4CA Live Opportunities",
    "U0001F4BC Open Trades",
    "U0001F4D3 Trade Journal",
    "U0001F4B0 Portfolio",
    "U0001F4CB Tax Log"
])

# ════ TAB 1: LIVE OPPORTUNITIES ════
with tab1:
    st.header("Live Market Chart")
    fig = make_candle_chart(selected_coin)
    st.plotly_chart(fig, use_container_width=True)
    st.divider()
    st.subheader("U0001F514 Pending Signals")
    signals_file = "logs/pending_signals.json"
    if os.path.exists(signals_file):
        with open(signals_file) as f:
            signals = json.load(f)
        if signals:
            for s in signals:
                col1, col2 = st.columns([3, 1])
                with col1:
                    score_col = ("green" if s["score"]>=80 else "orange" if s["score"]>=70 else "gray")
                    st.markdown(f"""
                    **{s["symbol"]}** — Confidence: :{score_col}[{s["score"]}/100]
                    RSI: {s["rsi"]} | MACD: {s["macd"]} | Entry: {s["entry"]}
                    Stop: {s["stop"]} | Target: {s["target"]} | R:R: {s["rr"]}
                    """)
                with col2:
                    if st.button("U00002705 APPROVE", key=s["symbol"]):
                        st.success(f"Approved {s['symbol']}! Place order on Binance.")
                    if st.button("U0000274C SKIP", key=f"skip_{s['symbol']}"):
                        st.info(f"Skipped {s['symbol']}")
                st.divider()
        else:
            st.info("No signals right now. Scanner runs every 4 hours.")
    else:
        st.info("No signal file yet. Run main.py to start scanning.")

# ════ TAB 2: OPEN TRADES ════
with tab2:
    st.header("U0001F4BC Open Trades")
    trades_file = "logs/open_trades.json"
    if os.path.exists(trades_file):
        with open(trades_file) as f:
            trades = json.load(f)
        if trades:
            exchange = get_exchange()
            for trade in trades:
                ticker = exchange.fetch_ticker(trade["symbol"])
                current = ticker["last"]
                pnl = (current - trade["entry"]) / trade["entry"] * 100
                pnl_local = pnl * trade["capital"] / 100
                pnl_color = "green" if pnl > 0 else "red"
                st.markdown(f"""
                **{trade["symbol"]}** | Entry: {trade["entry"]} | Now: {current:.4f}
                P&L: :{pnl_color}[{pnl:+.2f}% | {CURRENCY_SYMBOL}{pnl_local:+.0f}]
                Stop: {trade["stop"]} | Target: {trade["target"]}
                """)
                st.divider()
        else:
            st.info("No open trades currently.")
    else:
        st.info("No trades file yet.")

# ════ TAB 3: TRADE JOURNAL ════
with tab3:
    st.header("U0001F4D3 Trade Journal")
    from trade_logger import _load
    completed = _load("completed")
    if completed:
        df = pd.DataFrame(completed)
        st.dataframe(df[["symbol","open_date","close_date","entry","exit_price","pnl_pct","pnl_rs","result","confidence"]], use_container_width=True)
    else:
        st.info("No completed trades yet. Journal will fill up as you trade.")

# ════ TAB 4: PORTFOLIO ════
with tab4:
    st.header("U0001F4B0 Portfolio Overview")
    from trade_logger import get_portfolio_stats, _load
    stats = get_portfolio_stats()
    if stats:
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Trades", stats["total_trades"])
        col2.metric("Win Rate", f"{stats['win_rate']}%")
        col3.metric("Total P&L", f"{CURRENCY_SYMBOL}{stats['total_pnl_rs']:+,.0f}")
        col4.metric("Current Capital", f"{CURRENCY_SYMBOL}{TRADING_CAPITAL + stats['total_pnl_rs']:,.0f}")

        st.divider()
        st.subheader("U0001F4C8 Advanced Metrics")
        rf_value, rf_label     = get_recovery_factor()
        exp_value, exp_label   = get_expectancy()
        col5, col6 = st.columns(2)
        col5.metric(
            "Recovery Factor",
            f"{rf_value:.2f}" if rf_value is not None else "N/A",
            help="Net profit / Max drawdown. Target: > 2.0"
        )
        col6.metric(
            "Expectancy",
            f"{CURRENCY_SYMBOL}{exp_value:+.2f}" if exp_value is not None else "N/A",
            help="Expected profit per trade. Must stay positive."
        )
        if rf_value is not None:
            st.caption(f"Recovery Factor: {rf_label}")
        if exp_value is not None:
            st.caption(f"Expectancy: {exp_label}")
    else:
        st.info("Portfolio stats appear after first completed trade.")

# ════ TAB 5: TAX LOG ════
with tab5:
    tax_rate_pct = round(EFFECTIVE_TAX_RATE * 100, 1)
    tds_rate_pct = round(TDS_RATE * 100, 1)
    gst_rate_pct = round(GST_ON_FEES_RATE * 100, 1)
    st.header(f"U0001F4CB Tax Log — Estimated at your configured rates ({tax_rate_pct}% effective)")
    st.caption(
        f"Effective tax: {tax_rate_pct}%  |  TDS: {tds_rate_pct}%  |  "
        f"GST on fees: {gst_rate_pct}%  |  Use this log for tax reporting."
    )
    completed = _load("completed")
    if completed:
        tax_data = []
        for t in completed:
            pnl      = t.get("pnl_rs", 0)
            capital  = t.get("capital", 0)
            tax      = max(0, pnl * EFFECTIVE_TAX_RATE)
            tds      = capital * TDS_RATE
            # Estimate GST on trading fees (standard fee ~0.1% per side = 0.2% round-trip)
            est_fees = capital * 0.002
            gst      = est_fees * GST_ON_FEES_RATE
            tax_data.append({
                "Date"                       : t.get("close_date", "")[:10],
                "Coin"                       : t["symbol"],
                f"P&L ({CURRENCY_SYMBOL})"   : pnl,
                f"Tax ({CURRENCY_SYMBOL})"   : round(tax, 2),
                f"TDS ({CURRENCY_SYMBOL})"   : round(tds, 2),
                f"GST on Fees ({CURRENCY_SYMBOL})": round(gst, 2),
                "Result"                     : t.get("result", "")
            })
        df_tax = pd.DataFrame(tax_data)
        st.dataframe(df_tax, use_container_width=True)
        total_tax = df_tax[f"Tax ({CURRENCY_SYMBOL})"].sum()
        total_tds = df_tax[f"TDS ({CURRENCY_SYMBOL})"].sum()
        total_gst = df_tax[f"GST on Fees ({CURRENCY_SYMBOL})"].sum()
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Tax Liability",          f"{CURRENCY_SYMBOL}{total_tax:,.0f}")
        col2.metric("Total TDS/Withholding",        f"{CURRENCY_SYMBOL}{total_tds:,.0f}")
        col3.metric("Total GST on Fees",            f"{CURRENCY_SYMBOL}{total_gst:,.2f}")
        st.download_button("Download Tax CSV", df_tax.to_csv(index=False), "cryptomind_tax.csv")
    else:
        st.info("Tax log fills up as trades complete.")
