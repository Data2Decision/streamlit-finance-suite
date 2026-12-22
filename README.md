# Markets & Quantitative Finance Workbench (Streamlit)

A **10-in-1 interactive investing and trading dashboard** built with **Streamlit**, **Plotly**, and **yfinance**, styled with a custom light theme[cite: 13, 14].

## Modules Included

### 1. Calculators & Risk Management
1. **SIP Calculator** — Monthly investment, horizon, and expected return with area growth chart (`st.number_input`, `st.slider`, `st.metric`).
2. **Compound Interest / FD Calculator** — Fixed Deposit vs. custom compounding frequency with effective yield (EAR) and annual breakdown (`st.selectbox`, `st.radio`).
3. **Stock P&L Calculator** — Side-by-side buy/sell inputs with green/red delta metrics and a trade value waterfall bridge (`st.columns`).
4. **NSE Brokerage & Tax Calculator** — Intraday vs. Delivery toggle computing STT, exchange transaction charges, SEBI fees, stamp duty, GST, and breakeven points (`st.toggle`, `st.expander`).
5. **Position Size Calculator** — Capital, risk %, entry, and stop-loss sizing with a 1R–4R risk-reward target ladder.

### 2. Market Data & Charts (`yfinance` + Plotly)
6. **Stock Price Viewer** — Live ticker lookup (e.g., `RELIANCE.NS`) with custom date range, period high/low, annualized volatility, and price chart (`st.text_input`, `st.date_input`, `st.line_chart`).
7. **Compare Stocks** — Normalized return comparison (base 100) across multiple NSE tickers with a return leaderboard (`st.multiselect`).
8. **Moving Average Explorer** — Fast/slow MA sliders to spot bullish/bearish crossovers with `@st.cache_data` for instant slider updates.

### 3. Stateful Portfolio Apps (`st.session_state`)
9. **Live Watchlist** — Add/remove NSE tickers dynamically with latest quotes and daily % change.
10. **Paper-Trading Portfolio** — ₹10,00,000 simulated account supporting live/custom-price BUY & SELL orders, realized/unrealized P&L tracking, open holdings table, trade execution log, and donut allocation chart (`st.form`, `st.dataframe`).

## Run Locally
```bash
pip install -r requirements.txt
streamlit run app.py

Built for educational and quantitative learning purposes only. Not investment advice.
