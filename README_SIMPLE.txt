
# Simple Deployable Correlation App

Minimal Streamlit app with a public URL. Loads prices from a **hosted CSV URL** so friends can use it without uploads.

## Files to put in a public GitHub repo
- `app.py` (this app)
- `requirements.txt`

## 1) Create your prices CSV (locally, once)
Use your own pipeline (or yfinance) to build a wide CSV:
- First column: `Date` (YYYY-MM-DD)
- Next columns: one per ticker, values = Close prices

## 2) Host the CSV
- **GitHub**: add `prices.csv` to the repo → click **Raw** and copy URL (e.g., `https://raw.githubusercontent.com/.../prices.csv`)
- **Google Drive**: share with “Anyone with the link”; the app auto-converts your link to a direct download.
- **Dropbox**: use `?dl=1` at the end of the link.

## 3) Deploy on Streamlit Cloud
1. Push `app.py` and `requirements.txt` to a **public** GitHub repo.
2. Go to https://share.streamlit.io/ → **New app**.
3. Select your repo, branch, and set **Main file** = `app.py` → **Deploy**.
4. (Optional) In **Settings → Secrets**, add:
   ```
   CSV_URL = "https://raw.githubusercontent.com/<user>/<repo>/<branch>/prices.csv"
   ```
   Or simply paste your CSV URL in the app’s sidebar at runtime.

## 4) Use
- Choose **Hosted CSV URL (recommended)** in the sidebar and paste your CSV URL.
- Type a symbol and click **Find correlations** to see top-K positive and negative.
