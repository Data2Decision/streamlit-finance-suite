import datetime as dt
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf

# -----------------------------------------------------------------------------
# PAGE CONFIG
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Markets & Finance Workbench",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

CHART_COLORS = ["#1D4ED8", "#059669", "#0891B2", "#6366F1", "#D97706", "#4B5563"]


def clean_chart(fig, height=340):
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=10, r=10, t=40, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig


# -----------------------------------------------------------------------------
# CACHED DATA FETCHERS (yfinance)
# -----------------------------------------------------------------------------
@st.cache_data(ttl=300, show_spinner=False)
def fetch_history(ticker: str, start_date: dt.date, end_date: dt.date) -> pd.DataFrame:
    df = yf.download(
        ticker.strip().upper(),
        start=start_date,
        end=end_date + dt.timedelta(days=1),
        progress=False,
        auto_adjust=True,
    )
    if df.empty:
        return pd.DataFrame()
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df.index = pd.to_datetime(df.index)
    return df


@st.cache_data(ttl=120, show_spinner=False)
def fetch_latest_quote(ticker: str) -> dict:
    sym = ticker.strip().upper()
    try:
        df = yf.download(sym, period="5d", progress=False, auto_adjust=True)
        if df.empty:
            return {"ticker": sym, "price": None, "change_pct": None}
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        closes = df["Close"].dropna()
        if len(closes) == 0:
            return {"ticker": sym, "price": None, "change_pct": None}
        latest = float(closes.iloc[-1])
        prev = float(closes.iloc[-2]) if len(closes) >= 2 else latest
        chg_pct = ((latest - prev) / prev * 100.0) if prev != 0 else 0.0
        return {"ticker": sym, "price": latest, "change_pct": chg_pct}
    except Exception:
        return {"ticker": sym, "price": None, "change_pct": None}


# -----------------------------------------------------------------------------
# SESSION STATE
# -----------------------------------------------------------------------------
if "watchlist" not in st.session_state:
    st.session_state.watchlist = ["RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS"]

if "paper_cash" not in st.session_state:
    st.session_state.paper_cash = 1_000_000.0

if "paper_holdings" not in st.session_state:
    st.session_state.paper_holdings = {}

if "paper_realized_pnl" not in st.session_state:
    st.session_state.paper_realized_pnl = 0.0

if "paper_trades" not in st.session_state:
    st.session_state.paper_trades = []


# -----------------------------------------------------------------------------
# SIDEBAR NAVIGATION
# -----------------------------------------------------------------------------
with st.sidebar:
    st.title("📊 Finance Suite")
    st.caption("10-in-1 Investing & Trading Dashboard")
    st.divider()

    suite = st.radio(
        "Select Workspace",
        [
            "1. Calculators & Risk (1–5)",
            "2. Market Data & Charts (6–8)",
            "3. Watchlist & Paper Trading (9–10)",
        ],
    )

    st.divider()
    st.markdown("**Included Modules**")
    st.caption(
        "1. SIP Calculator\n"
        "2. Compound Interest / FD\n"
        "3. Stock P&L\n"
        "4. Brokerage & Tax\n"
        "5. Position Sizing\n"
        "6. Stock Price Viewer\n"
        "7. Compare Stocks\n"
        "8. Moving Average Explorer\n"
        "9. Live Watchlist\n"
        "10. Paper-Trading Portfolio"
    )
    st.divider()
    if st.button("Refresh Market Cache", use_container_width=True):
        st.cache_data.clear()
        st.toast("Cache cleared.")


# -----------------------------------------------------------------------------
# PAGE HEADER
# -----------------------------------------------------------------------------
st.title("Markets & Quantitative Finance Dashboard")
st.caption("SIP & FD Projections • Equity P&L & Brokerage • Position Sizing • Live NSE Charts • Moving Averages • Paper Trading")
st.divider()


# =============================================================================
# WORKSPACE 1: CALCULATORS & RISK (MODULES 1–5)
# =============================================================================
if suite == "1. Calculators & Risk (1–5)":
    t1, t2, t3, t4, t5 = st.tabs(
        [
            "1. SIP Calculator",
            "2. Compound / FD",
            "3. Stock P&L",
            "4. Brokerage & Tax",
            "5. Position Sizing",
        ]
    )

    # 1. SIP CALCULATOR (st.number_input, st.slider, st.metric)
    with t1:
        col_in, col_out = st.columns([1, 1.8], gap="medium")
        with col_in:
            with st.container(border=True):
                st.subheader("SIP Inputs")
                monthly_sip = st.number_input("Monthly Investment (₹)", min_value=500, max_value=2_000_000, value=25_000, step=1_000)
                sip_years = st.slider("Investment Horizon (Years)", 1, 40, 15)
                sip_rate = st.slider("Expected Annual Return (%)", 1.0, 30.0, 12.0, 0.5)

        months = sip_years * 12
        r_m = (sip_rate / 100.0) / 12.0
        invested = monthly_sip * months
        corpus = monthly_sip * (((1 + r_m) ** months - 1) / r_m) * (1 + r_m)
        wealth_gain = corpus - invested

        with col_out:
            with st.container(border=True):
                k1, k2, k3 = st.columns(3)
                k1.metric("Total Invested", f"₹{invested:,.0f}")
                k2.metric("Estimated Returns", f"₹{wealth_gain:,.0f}", delta=f"+{(wealth_gain / invested) * 100:.1f}%")
                k3.metric("Final Value", f"₹{corpus:,.0f}")

            with st.container(border=True):
                rows = []
                for yr in range(1, sip_years + 1):
                    n = yr * 12
                    inv = monthly_sip * n
                    val = monthly_sip * (((1 + r_m) ** n - 1) / r_m) * (1 + r_m)
                    rows.append({"Year": yr, "Invested (₹)": inv, "Total Value (₹)": val})
                fig_sip = px.area(
                    pd.DataFrame(rows),
                    x="Year",
                    y=["Invested (₹)", "Total Value (₹)"],
                    title="SIP Wealth Growth Trajectory",
                    color_discrete_sequence=["#94A3B8", "#1D4ED8"],
                )
                st.plotly_chart(clean_chart(fig_sip, 310), use_container_width=True)

    # 2. COMPOUND INTEREST / FD CALCULATOR (st.selectbox, st.radio)
    with t2:
        col_in, col_out = st.columns([1, 1.7], gap="medium")
        with col_in:
            with st.container(border=True):
                st.subheader("Compound / FD Inputs")
                fd_mode = st.radio("Mode", ["Fixed Deposit", "Custom Compounding"], horizontal=True)
                principal = st.number_input("Principal Amount (₹)", min_value=1_000, max_value=100_000_000, value=500_000, step=10_000)
                fd_rate = st.slider("Annual Interest Rate (%)", 1.0, 20.0, 7.5, 0.25)
                fd_years = st.slider("Tenure (Years)", 1, 30, 5)
                freq_map = {
                    "Annually (1x / yr)": 1,
                    "Semi-Annually (2x / yr)": 2,
                    "Quarterly (4x / yr — Standard FD)": 4,
                    "Monthly (12x / yr)": 12,
                    "Daily (365x / yr)": 365,
                }
                freq_choice = st.selectbox("Compounding Frequency", list(freq_map.keys()), index=2)
                n_comp = freq_map[freq_choice]

        maturity = principal * (1 + (fd_rate / 100.0) / n_comp) ** (n_comp * fd_years)
        interest_earned = maturity - principal
        ear = ((1 + (fd_rate / 100.0) / n_comp) ** n_comp - 1) * 100

        with col_out:
            with st.container(border=True):
                m1, m2, m3 = st.columns(3)
                m1.metric("Maturity Value", f"₹{maturity:,.2f}")
                m2.metric("Interest Earned", f"₹{interest_earned:,.2f}", delta=f"+{(interest_earned / principal) * 100:.1f}%")
                m3.metric("Effective Yield (EAR)", f"{ear:.2f}%")

            with st.container(border=True):
                yr_data = [
                    {
                        "Year": f"Year {y}",
                        "Principal": principal,
                        "Interest": principal * (1 + (fd_rate / 100.0) / n_comp) ** (n_comp * y) - principal,
                    }
                    for y in range(1, fd_years + 1)
                ]
                fig_fd = px.bar(
                    pd.DataFrame(yr_data),
                    x="Year",
                    y=["Principal", "Interest"],
                    title=f"{fd_mode} — Annual Breakdown",
                    barmode="stack",
                    color_discrete_sequence=["#CBD5E1", "#1D4ED8"],
                )
                st.plotly_chart(clean_chart(fig_fd, 300), use_container_width=True)

    # 3. STOCK P&L CALCULATOR (st.columns, green/red st.metric delta)
    with t3:
        left_b, right_b = st.columns([1, 1.4], gap="medium")
        with left_b:
            with st.container(border=True):
                st.subheader("Stock P&L Inputs")
                c_buy, c_sell = st.columns(2)
                with c_buy:
                    buy_px = st.number_input("Buy Price (₹)", min_value=0.05, value=1280.0, step=5.0)
                with c_sell:
                    sell_px = st.number_input("Sell Price (₹)", min_value=0.05, value=1395.0, step=5.0)
                qty = st.number_input("Quantity (Shares)", min_value=1, value=150, step=10)

        buy_val = buy_px * qty
        sell_val = sell_px * qty
        gross_pnl = sell_val - buy_val
        pnl_pct = (gross_pnl / buy_val) * 100 if buy_val > 0 else 0.0

        with right_b:
            with st.container(border=True):
                p1, p2, p3 = st.columns(3)
                p1.metric("Buy Value", f"₹{buy_val:,.2f}")
                p2.metric("Sell Value", f"₹{sell_val:,.2f}")
                p3.metric("Profit / Loss", f"₹{gross_pnl:+,.2f}", delta=f"{pnl_pct:+.2f}%")

            with st.container(border=True):
                fig_pnl = go.Figure(
                    go.Waterfall(
                        orientation="v",
                        measure=["relative", "relative", "total"],
                        x=["Buy Value", "P&L Change", "Sell Value"],
                        y=[buy_val, gross_pnl, sell_val],
                        increasing={"marker": {"color": "#059669"}},
                        decreasing={"marker": {"color": "#64748B"}},
                        totals={"marker": {"color": "#1D4ED8"}},
                    )
                )
                fig_pnl.update_layout(title="Trade Value Bridge (₹)")
                st.plotly_chart(clean_chart(fig_pnl, 270), use_container_width=True)

    # 4. BROKERAGE & TAX CALCULATOR (st.toggle, st.expander)
    with t4:
        col_in, col_out = st.columns([1, 1.6], gap="medium")
        with col_in:
            with st.container(border=True):
                st.subheader("NSE Brokerage & Tax")
                is_intraday = st.toggle("Intraday Mode (Off = Delivery)", value=True)
                b_buy = st.number_input("Buy Price (₹)", min_value=0.05, value=500.0, step=1.0, key="b_buy")
                b_sell = st.number_input("Sell Price (₹)", min_value=0.05, value=518.0, step=1.0, key="b_sell")
                b_qty = st.number_input("Quantity", min_value=1, value=250, step=10, key="b_qty")

        buy_turn = b_buy * b_qty
        sell_turn = b_sell * b_qty
        turnover = buy_turn + sell_turn
        gross_p = sell_turn - buy_turn

        if is_intraday:
            brokerage = min(20.0, 0.0003 * buy_turn) + min(20.0, 0.0003 * sell_turn)
            stt = 0.00025 * sell_turn
            stamp = 0.00003 * buy_turn
        else:
            brokerage = 0.0
            stt = 0.001 * turnover
            stamp = 0.00015 * buy_turn

        exch_txn = 0.0000297 * turnover
        sebi_fee = 0.000001 * turnover
        gst = 0.18 * (brokerage + exch_txn + sebi_fee)
        tot_charges = brokerage + stt + exch_txn + sebi_fee + stamp + gst
        net_p = gross_p - tot_charges
        breakeven = tot_charges / b_qty

        with col_out:
            with st.container(border=True):
                k1, k2, k3, k4 = st.columns(4)
                k1.metric("Turnover", f"₹{turnover:,.0f}")
                k2.metric("Gross P&L", f"₹{gross_p:+,.2f}")
                k3.metric("Total Charges", f"₹{tot_charges:,.2f}")
                k4.metric("Net P&L", f"₹{net_p:+,.2f}", delta=f"BE: +{breakeven:.2f} pts")

            with st.expander("View Tax & Statutory Breakdown (STT, GST, Stamp, SEBI)", expanded=True):
                tax_df = pd.DataFrame(
                    {
                        "Component": [
                            "Brokerage",
                            "STT (Securities Transaction Tax)",
                            "NSE Exchange Transaction Charge",
                            "SEBI Turnover Charges",
                            "Stamp Duty",
                            "GST (18%)",
                            "Total Charges",
                        ],
                        "Amount (₹)": [
                            round(brokerage, 2),
                            round(stt, 2),
                            round(exch_txn, 2),
                            round(sebi_fee, 2),
                            round(stamp, 2),
                            round(gst, 2),
                            round(tot_charges, 2),
                        ],
                    }
                )
                st.dataframe(tax_df, use_container_width=True, hide_index=True)

    # 5. POSITION SIZE CALCULATOR
    with t5:
        col_in, col_out = st.columns([1, 1.6], gap="medium")
        with col_in:
            with st.container(border=True):
                st.subheader("Position Sizing Inputs")
                capital = st.number_input("Trading Capital (₹)", min_value=5_000.0, value=500_000.0, step=25_000.0)
                risk_pct = st.slider("Max Risk per Trade (%)", 0.25, 5.0, 1.0, 0.25)
                entry_px = st.number_input("Entry Price (₹)", min_value=0.05, value=620.0, step=1.0)
                sl_px = st.number_input("Stop-Loss Price (₹)", min_value=0.05, value=602.0, step=1.0)

        risk_per_sh = abs(entry_px - sl_px)
        with col_out:
            if risk_per_sh == 0:
                st.error("Entry Price and Stop-Loss Price cannot be equal.")
            else:
                side_label = "LONG" if entry_px > sl_px else "SHORT"
                max_risk_rs = capital * (risk_pct / 100.0)
                shares = int(max_risk_rs // risk_per_sh)
                pos_val = shares * entry_px
                cap_used = (pos_val / capital) * 100

                with st.container(border=True):
                    r1, r2, r3 = st.columns(3)
                    r1.metric(f"Shares ({side_label})", f"{shares:,}")
                    r2.metric("Capital At Risk", f"₹{max_risk_rs:,.0f}", delta=f"₹{risk_per_sh:.2f}/share")
                    r3.metric("Position Value", f"₹{pos_val:,.0f}", delta=f"{cap_used:.1f}% of Capital")

                with st.container(border=True):
                    st.markdown("**Risk-Reward Target Ladder**")
                    sign = 1 if entry_px > sl_px else -1
                    ladder = pd.DataFrame(
                        [
                            {
                                "R-Multiple": f"1 : {r}",
                                "Target Price (₹)": round(entry_px + sign * r * risk_per_sh, 2),
                                "Projected Profit (₹)": f"₹{shares * r * risk_per_sh:,.2f}",
                                "Account Return (%)": f"+{(shares * r * risk_per_sh / capital) * 100:.2f}%",
                            }
                            for r in [1, 2, 3, 4]
                        ]
                    )
                    st.dataframe(ladder, use_container_width=True, hide_index=True)


# =============================================================================
# WORKSPACE 2: MARKET DATA & CHARTS (MODULES 6–8)
# =============================================================================
elif suite == "2. Market Data & Charts (6–8)":
    t6, t7, t8 = st.tabs(["6. Stock Price Viewer", "7. Compare Stocks", "8. Moving Average Explorer"])

    # 6. STOCK PRICE VIEWER (st.text_input, st.date_input, st.line_chart, yfinance)
    with t6:
        with st.container(border=True):
            v1, v2, v3 = st.columns([1.4, 1, 1])
            with v1:
                v_ticker = st.text_input("Ticker Symbol", value="RELIANCE.NS", key="v_tick")
            with v2:
                v_start = st.date_input("Start Date", value=dt.date.today() - dt.timedelta(days=180), key="v_start")
            with v3:
                v_end = st.date_input("End Date", value=dt.date.today(), key="v_end")

        if v_start >= v_end:
            st.warning("Start Date must be earlier than End Date.")
        else:
            with st.spinner(f"Loading {v_ticker.upper()}..."):
                hist = fetch_history(v_ticker, v_start, v_end)

            if hist.empty or "Close" not in hist.columns:
                st.error(f"No data found for `{v_ticker.upper()}`.")
            else:
                last_px = float(hist["Close"].iloc[-1])
                first_px = float(hist["Close"].iloc[0])
                ret_pct = ((last_px - first_px) / first_px) * 100
                hi_px = float(hist["High"].max()) if "High" in hist.columns else float(hist["Close"].max())
                lo_px = float(hist["Low"].min()) if "Low" in hist.columns else float(hist["Close"].min())
                ann_vol = float(hist["Close"].pct_change().std() * np.sqrt(252) * 100)

                with st.container(border=True):
                    m1, m2, m3, m4 = st.columns(4)
                    m1.metric("Latest Close", f"₹{last_px:,.2f}", delta=f"{ret_pct:+.2f}%")
                    m2.metric("Period High", f"₹{hi_px:,.2f}")
                    m3.metric("Period Low", f"₹{lo_px:,.2f}")
                    m4.metric("Ann. Volatility", f"{ann_vol:.1f}%")

                with st.container(border=True):
                    st.line_chart(hist["Close"], height=380, use_container_width=True, color="#1D4ED8")

    # 7. COMPARE STOCKS (st.multiselect, normalized returns)
    with t7:
        universe = [
            "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS", "ICICIBANK.NS",
            "SBIN.NS", "ITC.NS", "BHARTIARTL.NS", "LT.NS", "BAJFINANCE.NS", "^NSEI",
        ]
        with st.container(border=True):
            c1, c2 = st.columns([2.2, 1])
            with c1:
                picks = st.multiselect("Select Tickers to Compare", options=universe, default=["RELIANCE.NS", "TCS.NS", "HDFCBANK.NS"])
            with c2:
                days_win = st.selectbox("Lookback Period", [90, 180, 365, 730], index=1, format_func=lambda d: f"{d} Days")

        if len(picks) < 2:
            st.info("Select at least 2 tickers to compare normalized returns.")
        else:
            norm_data = {}
            s_dt = dt.date.today() - dt.timedelta(days=days_win)
            e_dt = dt.date.today()
            for sym in picks:
                df_s = fetch_history(sym, s_dt, e_dt)
                if not df_s.empty and "Close" in df_s.columns:
                    s = df_s["Close"].dropna()
                    if not s.empty:
                        norm_data[sym] = (s / s.iloc[0]) * 100.0

            if norm_data:
                cmp_df = pd.DataFrame(norm_data).ffill()
                g_col, r_col = st.columns([2, 1], gap="medium")
                with g_col:
                    with st.container(border=True):
                        fig_cmp = px.line(
                            cmp_df,
                            title="Normalized Growth of ₹100 Invested",
                            labels={"value": "Indexed Value", "variable": "Ticker", "index": "Date"},
                            color_discrete_sequence=CHART_COLORS,
                        )
                        fig_cmp.update_layout(hovermode="x unified")
                        st.plotly_chart(clean_chart(fig_cmp, 380), use_container_width=True)

                with r_col:
                    with st.container(border=True):
                        st.subheader("Return Leaderboard")
                        lb = pd.DataFrame(
                            {
                                "Ticker": cmp_df.columns,
                                "Return (%)": [round(cmp_df[c].iloc[-1] - 100.0, 2) for c in cmp_df.columns],
                            }
                        ).sort_values("Return (%)", ascending=False)
                        st.dataframe(lb, use_container_width=True, hide_index=True)

    # 8. MOVING AVERAGE EXPLORER (@st.cache_data + sliders + crossovers)
    with t8:
        with st.container(border=True):
            m1, m2, m3 = st.columns([1.2, 1, 1])
            with m1:
                ma_sym = st.text_input("Ticker", value="INFY.NS", key="ma_sym")
            with m2:
                fast_w = st.slider("Fast MA (Days)", 5, 50, 20)
            with m3:
                slow_w = st.slider("Slow MA (Days)", 20, 200, 50)

        if fast_w >= slow_w:
            st.warning("Fast MA window must be shorter than Slow MA window.")
        else:
            ma_df = fetch_history(ma_sym, dt.date.today() - dt.timedelta(days=365), dt.date.today()).copy()
            if ma_df.empty:
                st.error(f"Could not load data for `{ma_sym.upper()}`.")
            else:
                ma_df["Fast_MA"] = ma_df["Close"].rolling(fast_w).mean()
                ma_df["Slow_MA"] = ma_df["Close"].rolling(slow_w).mean()
                diff = ma_df["Fast_MA"] - ma_df["Slow_MA"]
                bull = ma_df[(diff.shift(1) <= 0) & (diff > 0)]
                bear = ma_df[(diff.shift(1) >= 0) & (diff < 0)]

                with st.container(border=True):
                    k1, k2, k3 = st.columns(3)
                    k1.metric("Bullish Crossovers (1Y)", len(bull))
                    k2.metric("Bearish Crossovers (1Y)", len(bear))
                    k3.metric("Current Regime", "Bullish" if diff.iloc[-1] > 0 else "Bearish")

                with st.container(border=True):
                    fig_ma = go.Figure()
                    fig_ma.add_trace(go.Scatter(x=ma_df.index, y=ma_df["Close"], name="Close", line=dict(color="#94A3B8", width=1.6)))
                    fig_ma.add_trace(go.Scatter(x=ma_df.index, y=ma_df["Fast_MA"], name=f"{fast_w}D MA", line=dict(color="#1D4ED8", width=2.2)))
                    fig_ma.add_trace(go.Scatter(x=ma_df.index, y=ma_df["Slow_MA"], name=f"{slow_w}D MA", line=dict(color="#D97706", width=2.2)))
                    fig_ma.add_trace(
                        go.Scatter(
                            x=bull.index, y=bull["Close"], mode="markers", name="Bullish Cross",
                            marker=dict(symbol="triangle-up", size=12, color="#059669"),
                        )
                    )
                    fig_ma.add_trace(
                        go.Scatter(
                            x=bear.index, y=bear["Close"], mode="markers", name="Bearish Cross",
                            marker=dict(symbol="triangle-down", size=12, color="#4B5563"),
                        )
                    )
                    fig_ma.update_layout(title=f"{ma_sym.upper()} — {fast_w}D / {slow_w}D Moving Averages", hovermode="x unified")
                    st.plotly_chart(clean_chart(fig_ma, 400), use_container_width=True)


# =============================================================================
# WORKSPACE 3: WATCHLIST & PAPER TRADING (MODULES 9–10)
# =============================================================================
else:
    t9, t10 = st.tabs(["9. Live Watchlist", "10. Paper-Trading Portfolio"])

    # 9. WATCHLIST (st.session_state)
    with t9:
        with st.container(border=True):
            w1, w2 = st.columns([2.5, 1])
            with w1:
                add_sym = st.text_input("Add Ticker", value="", label_visibility="collapsed", placeholder="Enter ticker e.g. SBIN.NS")
            with w2:
                if st.button("Add to Watchlist", use_container_width=True, type="primary"):
                    clean = add_sym.strip().upper()
                    if clean and clean not in st.session_state.watchlist:
                        st.session_state.watchlist.append(clean)
                        st.rerun()

        if not st.session_state.watchlist:
            st.info("Your watchlist is empty. Add a symbol above.")
        else:
            grid_cols = st.columns(min(4, len(st.session_state.watchlist)))
            for idx, sym in enumerate(st.session_state.watchlist):
                q = fetch_latest_quote(sym)
                px_txt = f"₹{q['price']:,.2f}" if q["price"] is not None else "N/A"
                delta_txt = f"{q['change_pct']:+.2f}%" if q["change_pct"] is not None else None
                with grid_cols[idx % len(grid_cols)]:
                    with st.container(border=True):
                        st.metric(sym, px_txt, delta=delta_txt)
                        if st.button("Remove", key=f"del_{sym}", use_container_width=True):
                            st.session_state.watchlist.remove(sym)
                            st.rerun()

    # 10. PAPER-TRADING PORTFOLIO (st.form, st.dataframe, st.session_state)
    with t10:
        h_rows = []
        tot_inv = 0.0
        tot_cur = 0.0
        for sym, pos in st.session_state.paper_holdings.items():
            q = fetch_latest_quote(sym)
            ltp = q["price"] if q["price"] is not None else pos["avg_price"]
            inv = pos["qty"] * pos["avg_price"]
            cur = pos["qty"] * ltp
            upnl = cur - inv
            upct = (upnl / inv) * 100 if inv > 0 else 0.0
            tot_inv += inv
            tot_cur += cur
            h_rows.append(
                {
                    "Ticker": sym,
                    "Qty": pos["qty"],
                    "Avg Cost (₹)": round(pos["avg_price"], 2),
                    "LTP (₹)": round(ltp, 2),
                    "Market Value (₹)": round(cur, 2),
                    "Unrealized P&L (₹)": round(upnl, 2),
                    "P&L (%)": round(upct, 2),
                }
            )

        unrealized_tot = tot_cur - tot_inv
        net_equity = st.session_state.paper_cash + tot_cur

        with st.container(border=True):
            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Net Account Value", f"₹{net_equity:,.0f}")
            k2.metric("Available Cash", f"₹{st.session_state.paper_cash:,.0f}")
            k3.metric("Unrealized P&L", f"₹{unrealized_tot:+,.0f}")
            k4.metric("Realized P&L", f"₹{st.session_state.paper_realized_pnl:+,.0f}")

        left_t, right_t = st.columns([1, 1.7], gap="medium")

        with left_t:
            with st.container(border=True):
                st.subheader("Place Order")
                with st.form("order_ticket_form"):
                    o_sym = st.text_input("Ticker Symbol", value="RELIANCE.NS").strip().upper()
                    o_side = st.radio("Side", ["BUY", "SELL"], horizontal=True)
                    o_qty = st.number_input("Quantity", min_value=1, value=25, step=1)
                    o_custom = st.number_input("Custom Price (₹) — 0 for Live Price", min_value=0.0, value=0.0, step=1.0)
                    exec_btn = st.form_submit_button("Execute Order", use_container_width=True, type="primary")

                if exec_btn:
                    px_exec = o_custom if o_custom > 0 else fetch_latest_quote(o_sym)["price"]
                    if not px_exec or px_exec <= 0:
                        st.error(f"Unable to fetch live price for `{o_sym}`.")
                    else:
                        val = px_exec * o_qty
                        holdings = st.session_state.paper_holdings
                        if o_side == "BUY":
                            if val > st.session_state.paper_cash:
                                st.error(f"Insufficient cash. Need ₹{val:,.2f}.")
                            else:
                                st.session_state.paper_cash -= val
                                if o_sym in holdings:
                                    nq = holdings[o_sym]["qty"] + o_qty
                                    na = ((holdings[o_sym]["qty"] * holdings[o_sym]["avg_price"]) + val) / nq
                                    holdings[o_sym] = {"qty": nq, "avg_price": na}
                                else:
                                    holdings[o_sym] = {"qty": o_qty, "avg_price": px_exec}
                                st.session_state.paper_trades.append(
                                    {"Time": dt.datetime.now().strftime("%H:%M:%S"), "Side": "BUY", "Ticker": o_sym, "Qty": o_qty, "Price (₹)": round(px_exec, 2), "Value (₹)": round(val, 2)}
                                )
                                st.rerun()
                        else:
                            if o_sym not in holdings or holdings[o_sym]["qty"] < o_qty:
                                st.error(f"Not enough shares of `{o_sym}` to sell.")
                            else:
                                real = (px_exec - holdings[o_sym]["avg_price"]) * o_qty
                                st.session_state.paper_realized_pnl += real
                                st.session_state.paper_cash += val
                                rem = holdings[o_sym]["qty"] - o_qty
                                if rem == 0:
                                    del holdings[o_sym]
                                else:
                                    holdings[o_sym]["qty"] = rem
                                st.session_state.paper_trades.append(
                                    {"Time": dt.datetime.now().strftime("%H:%M:%S"), "Side": "SELL", "Ticker": o_sym, "Qty": o_qty, "Price (₹)": round(px_exec, 2), "Value (₹)": round(val, 2)}
                                )
                                st.rerun()

                if st.button("Reset Paper Account (₹10L)", use_container_width=True):
                    st.session_state.paper_cash = 1_000_000.0
                    st.session_state.paper_holdings = {}
                    st.session_state.paper_realized_pnl = 0.0
                    st.session_state.paper_trades = []
                    st.rerun()

        with right_t:
            with st.container(border=True):
                st.subheader("Open Holdings")
                if h_rows:
                    st.dataframe(pd.DataFrame(h_rows), use_container_width=True, hide_index=True)
                else:
                    st.info("No active holdings. Place a BUY order on the left to start trading.")

            with st.container(border=True):
                st.subheader("Portfolio Allocation")
                alloc = [{"Asset": r["Ticker"], "Value": r["Market Value (₹)"]} for r in h_rows] + [
                    {"Asset": "Cash", "Value": st.session_state.paper_cash}
                ]
                fig_alloc = px.pie(
                    pd.DataFrame(alloc),
                    names="Asset",
                    values="Value",
                    hole=0.5,
                    color_discrete_sequence=CHART_COLORS,
                )
                st.plotly_chart(clean_chart(fig_alloc, 280), use_container_width=True)

        if st.session_state.paper_trades:
            with st.expander("Trade Execution Log", expanded=False):
                st.dataframe(pd.DataFrame(st.session_state.paper_trades)[::-1], use_container_width=True, hide_index=True)