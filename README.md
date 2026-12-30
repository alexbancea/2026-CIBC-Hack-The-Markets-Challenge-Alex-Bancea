# CIBC Hack the Market — January 2026

**3rd Place | Quantitative Trading Competition**

Developed an LLM-based sentiment trading strategy for AAPL, MSFT and TSLA within an approximately three-hour competition hosted by CIBC Capital Markets.

## Competition Context

The competition provided historical equity price data alongside synthetic financial news understood to have been generated based on existing price action.

The objective was to extract sentiment from the supplied news and construct a trading strategy capable of capturing relationships embedded within the competition dataset.

As the precise data-generating process and judging criteria are unknown, performance should be interpreted within the competition environment rather than as evidence of genuine predictive alpha.

## Methodology

### Sentiment Extraction

- Used Gemini 2.5 Flash to assign sentiment scores between −1 and +1 to financial news summaries.
- Implemented batched API requests, structured response parsing and error handling.

### Trading Strategy

- Lagged sentiment scores by one observed trading date.
- Constructed exponentially weighted moving-average signals to emphasize recent sentiment.
- Generated long, short and neutral positions based on signal thresholds.
- Constructed an equal-weight portfolio across the three equities.

### Hyperparameter Optimization

Implemented a vectorized grid search over 42 combinations of EMA spans and sentiment thresholds.

The configuration maximizing the in-sample Sharpe ratio used:

- EMA span: 5
- Sentiment threshold: 0.5
- Long when signal > 0.5
- Short when signal < −0.5
- Neutral otherwise

## Results

The competition backtest covers 124 price dates from January 3 to June 30, 2023.

| Metric | Baseline | Optimized Strategy |
|---|---:|---:|
| Total return | 30.79% | 33.05% |
| Annualized volatility | 21.65% | 12.81% |
| Annualized Sharpe ratio | 2.65 | 4.60 |
| Maximum drawdown | −7.70% | −3.39% |

The Sharpe-maximizing configuration reduced realized volatility while modestly increasing total return. However, the daily rebalanced equal-weight equity benchmark returned 78.12%, outperforming both strategies in absolute return.

### Portfolio Performance

![Strategy comparison](results/figures/part3_cell7_0.png)

### Hyperparameter Sensitivity

![Sharpe ratio heatmap](results/figures/part3_cell8_0.png)

![Total return heatmap](results/figures/part3_cell8_1.png)

## Limitations

- Synthetic news may encode information about the underlying price movements.
- Hyperparameter optimization and evaluation were performed on the same sample, without an independent holdout.
- Transaction costs, slippage, financing and short-borrow constraints were not modelled.
- Baseline and optimized performance metrics use slightly different annualization conventions.
- Historical SPY comparisons are retained but could not be independently reproduced from the recovered data.

The competition placement reflects performance within the competition's framework, not demonstrated real-world trading profitability.

## Repository Contents

| File | Description |
|---|---|
| `notebooks/part1.ipynb` | LLM sentiment extraction |
| `notebooks/part2.ipynb` | Baseline strategy and backtesting |
| `notebooks/part3.ipynb` | Hyperparameter optimization |
| `results/` | Saved aggregate results and original figures |
| `scripts/verify_saved_results.py` | Offline numerical verification |

## Reproduction

The original competition implementation has been preserved, with subsequent modifications limited to documentation, credential security and reproducibility.

Competition datasets and observation-level outputs are excluded from public distribution.

Install dependencies using Python 3.12 or later:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

With authorized copies of the original price, sentiment and position datasets, verify the saved results offline:

```powershell
.\.venv\Scripts\python.exe scripts\verify_saved_results.py --data-dir "path\to\authorized\data"
```

The verification script reproduces the principal reported results without making additional Gemini API calls. Exact reproduction of all historical benchmark results is not guaranteed.

The sentiment extraction notebook requires the competition-provided news dataset and a `GOOGLE_API_KEY` environment variable. The original legacy Gemini SDK is retained.

## Tools

Python · pandas · NumPy · Matplotlib · Gemini API · yfinance · Jupyter