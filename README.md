# PLANS

## NEPSE CALENDAR

```
nepse_calendar(args: year) // not confirmed
returns trading days
```

## DATA FETCHER(NEPSE CALENDAR)

```
data_fetcher(nepse_calendar(year))
returns raw_data, cleaned_data, feature_ready_data
```

## FEATURES

The full NEPSE feature set (169 features) is defined in
`src/features/definitions.py` and built in five groups by
`NEPSEAI.features()` in `src/main.py`.

| Group | Count | Module | What it captures |
| --- | ---: | --- | --- |
| stock | 70 | `stock.py` | returns, SMAs/EMAs, RSI, ATR, volatility, candles, volume, turnover, Bollinger, MACD, momentum, highs/lows, stochastic, OBV, gap, mean reversion, skew, volume-price correlation |
| market | 26 | `market.py` | market return/volatility, breadth, advance/decline, participation, turnover trend |
| structure | 13 | `structure.py` | 52-week position, breakouts, volume/turnover z-scores, liquidity, interactions |
| sector | 11 | `sector.py` | deviation from the stock's NEPSE sector median |
| cross_sectional | 49 | `cross_sectional.py` | per-date percentile ranks of the stock signals |

```
pipeline = NEPSEAI("data")
pipeline.load()
pipeline.cleaning()
feature_df = pipeline.features()
```

`features()` also returns the raw OHLC columns and the three calendar
proxies (`number_of_stocks`, `total_volume`, `total_turnover`), which are
excluded from `FEATURES` exactly as in the NEPSE model.

`NEPSEAI.run()` writes both `cleaned/data.csv` and `cleaned/features.csv`.

## SIMPLE WEB DASHBOARD

A small live market dashboard using AsyncNepse and FastAPI. No build step,
no database, no auth.

```
backend/
  main.py        # health + dashboard API, serves the frontend
frontend/
  index.html
  styles.css
  app.js
```

Run it from the repo root:

```bash
source .venv/bin/activate
pip install -r requirements.txt
uvicorn backend.main:app --reload
```

Open <http://127.0.0.1:8000>. The page shows the NEPSE index, market
summary, top gainers/losers, and a searchable stock table. Data is fetched
from AsyncNepse and cached for 30 seconds.

API:

- `GET /api/health`
- `GET /api/dashboard`

## TRAIN AND TEST

### LambdaRank (1-day)

`train.py` trains a LightGBM LambdaRank model on the 169 features in
`cleaned/features.csv`. It uses the next-day return as a per-date percentile
relevance label, splits the dates 70/15/15 into train/validation/test, and saves
the ranker to `models/lambdarank_1d.pkl`.

`test.py` loads that model, evaluates it on the held-out dates (IC,
NDCG@5, top-5 return), and prints the top 5 stocks for the latest date.
Use `python test.py --date YYYY-MM-DD` to compare the model's top 5 with
the actual ranks on a past date.

```bash
python train.py
python test.py
```

`lightgbm` and `joblib` are listed in `requirements.txt`.
