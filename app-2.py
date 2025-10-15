
import io
from datetime import date
import re
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Equity Correlation Finder (India)", page_icon="📈")
st.title("📈 Equity Correlation Finder (India)")
st.caption("Type an NSE symbol (e.g., TCS.NS) to see the top K positively and negatively correlated equities. Uses Pearson correlation of daily % returns.")

# ---- Sidebar ----
st.sidebar.header("Data Source")
source = st.sidebar.radio(
    "Choose how to load prices",
    ["Hosted CSV URL (recommended)", "Upload CSV", "Download via yfinance"]
)

DEFAULT_CSV_URL = st.secrets.get("CSV_URL", "")
csv_url = ""
if source == "Hosted CSV URL (recommended)":
    csv_url = st.sidebar.text_input(
        "CSV URL (GitHub raw / Google Drive / Dropbox)",
        value=DEFAULT_CSV_URL
    )
start_date = st.sidebar.text_input("Start date (YYYY-MM-DD)", value="2018-01-01")
end_date = st.sidebar.text_input("End date (YYYY-MM-DD)", value=str(date.today()))
top_k = st.sidebar.slider("Top K", 3, 20, 5, 1)

st.sidebar.markdown("**CSV format:** First column `Date` (YYYY-MM-DD), then one column per ticker (Close prices).")

def _gdrive_direct(link: str) -> str:
    m = re.search(r"/d/([a-zA-Z0-9_-]+)", link)
    if m:
        return f"https://drive.google.com/uc?export=download&id={m.group(1)}"
    m = re.search(r"[?&]id=([a-zA-Z0-9_-]+)", link)
    if m:
        return f"https://drive.google.com/uc?export=download&id={m.group(1)}"
    return link

@st.cache_data(show_spinner=True)
def load_from_url(url: str) -> pd.DataFrame:
    if "drive.google.com" in url.lower():
        url = _gdrive_direct(url)
    df = pd.read_csv(url)
    if "Date" in df.columns:
        df["Date"] = pd.to_datetime(df["Date"])
        df = df.set_index("Date").sort_index()
    else:
        first = df.columns[0]
        df[first] = pd.to_datetime(df[first])
        df = df.set_index(first).sort_index()
    return df

@st.cache_data(show_spinner=True)
def load_from_file(file_bytes: bytes) -> pd.DataFrame:
    df = pd.read_csv(io.BytesIO(file_bytes))
    if "Date" in df.columns:
        df["Date"] = pd.to_datetime(df["Date"])
        df = df.set_index("Date").sort_index()
    else:
        first = df.columns[0]
        df[first] = pd.to_datetime(df[first])
        df = df.set_index(first).sort_index()
    return df

@st.cache_data(show_spinner=True)
def download_prices(tickers, start, end):
    import yfinance as yf
    data = yf.download(tickers, start=start, end=end, auto_adjust=True, group_by="ticker", progress=False)
    frames = []
    # If you want yfinance, keep 'tickers' as a list/iterable; otherwise rely on hosted/upload CSV.
    for t in tickers if isinstance(tickers, (list, tuple, set)) else []:
        try:
            if isinstance(data.columns, pd.MultiIndex):
                s = data[(t, "Close")].rename(t)
            else:
                s = data["Close"].rename(t)
            frames.append(s)
        except Exception:
            pass
    if not frames:
        return pd.DataFrame()
    wide = pd.concat(frames, axis=1).sort_index()
    wide.index.name = "Date"
    return wide

def compute_returns(price_df: pd.DataFrame) -> pd.DataFrame:
    rets = price_df.pct_change().replace([np.inf, -np.inf], np.nan).dropna(how="all")
    keep = rets.count()[rets.count() > 50].index
    return rets[keep]

def top_correlations(returns_df: pd.DataFrame, symbol: str, k: int = 5):
    if symbol not in returns_df.columns:
        return None, None, f"Symbol '{symbol}' not found in data."
    corr = returns_df.corr()[symbol].drop(symbol).dropna()
    pos = corr.sort_values(ascending=False).head(k)
    neg = corr.sort_values(ascending=True).head(k)
    return pos, neg, None

prices = pd.DataFrame()

if source == "Hosted CSV URL (recommended)":
    if csv_url:
        with st.spinner("Loading hosted CSV..."):
            try:
                prices = load_from_url(csv_url)
                st.success(f"Loaded hosted CSV: {prices.shape[0]} rows × {prices.shape[1]} cols")
            except Exception as e:
                st.error(f"Failed to load CSV from URL: {e}")
    else:
        st.info("Paste a CSV URL in the sidebar.")
elif source == "Upload CSV":
    uploaded = st.file_uploader("Upload prices.csv", type=["csv"])
    if uploaded is not None:
        with st.spinner("Reading CSV..."):
            try:
                prices = load_from_file(uploaded.read())
                st.success(f"Loaded uploaded CSV: {prices.shape[0]} rows × {prices.shape[1]} cols")
            except Exception as e:
                st.error(f"Failed to read CSV: {e}")
else:
    st.warning("yfinance mode requires a ticker list inside your CSV or in code. Prefer hosted/upload CSV for sharing.")

if not prices.empty:
    st.subheader("Data Snapshot")
    st.dataframe(prices.tail())

    returns = compute_returns(prices)

    st.subheader("🔎 Correlation Search")
    default_symbol = "TCS.NS" if ("TCS.NS" in returns.columns) else (returns.columns[0] if len(returns.columns) else "")
    query = st.text_input("Enter NSE symbol (e.g., TCS.NS)", value=default_symbol)
    if st.button("Find correlations"):
        with st.spinner("Computing..."):
            pos, neg, err = top_correlations(returns, query, k=top_k)
        if err:
            st.error(err)
        else:
            c1, c2 = st.columns(2)
            with c1:
                st.markdown(f"**Top {top_k} Positive vs. {query}**")
                st.dataframe(pos.to_frame("Correlation"))
            with c2:
                st.markdown(f"**Top {top_k} Negative vs. {query}**")
                st.dataframe(neg.to_frame("Correlation"))
            st.caption("Computed on daily % returns of Close prices over the loaded period.")
