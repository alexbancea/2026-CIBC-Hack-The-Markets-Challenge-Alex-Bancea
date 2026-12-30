# CIBC Hack the Market — January 2026

Third-place competition submission by Alex Bancea, developed in approximately three hours. This recovered project explores LLM-derived news sentiment for trading AAPL, MSFT, and TSLA. The original prompts, strategy, parameter grid, calculations, and saved figures are preserved; the embedded API credential was replaced with an environment variable.

## Methodology

- **Sentiment:** Gemini 2.5 Flash scores news summaries from −1 to +1 in batches of 20. The original parser substitutes neutral scores on errors and caches the results.
- **Baseline:** sentiment is lagged by one observed price date, smoothed with a span-3 exponential moving average, and converted to long/short/flat positions using its sign. Daily portfolio returns average position-weighted close-to-close returns across the three stocks.
- **Optimization:** 42 combinations of EMA spans `[1, 2, 3, 5, 7, 10]` and thresholds `[0, 0.083, 0.167, 0.250, 0.333, 0.417, 0.500]` are evaluated on the same sample. The best-Sharpe configuration uses span 5 and threshold 0.5: long above +0.5, short below −0.5, otherwise flat.

## Results

The backtest covers 124 price dates from January 3 to June 30, 2023.

| Metric | Baseline | Best-Sharpe configuration |
|---|---:|---:|
| Total return | 30.79% | 33.05% |
| Annualized volatility | 21.65% | 12.81% |
| Annualized Sharpe | 2.65 | 4.60 |
| Maximum drawdown | −7.70% | −3.39% |

The return-maximizing configuration was span 2, threshold 0.0, returning 50.40%. The same-universe benchmark returned 78.12%, outperforming both strategies. Although labeled “Buy & Hold” in the original figures, it implements daily rebalanced equal weights.

![Original strategy comparison](results/figures/part3_cell7_0.png)

[Saved aggregate results](results/saved_results.json) and [original figures](results/figures/) accompany the notebooks. Offline verification matched the baseline, saved leading grid rows and selected parameters, optimized metrics, and same-universe relative metrics without new Gemini calls. Full historical SPY data was not recovered: its saved comparisons remain unverified and cover only 123 dates through June 29.

## Interpretation and limitations

The news was understood to be **synthetically generated from existing price action**. The exact data-generating mechanism and competition scoring methodology are unknown. A one-date lag does not establish independence from prices or eliminate upstream leakage.

Optimization and evaluation use the same short sample, with no holdout or live trading evidence. **Third-place competition performance does not establish genuine out-of-sample trading performance.** Costs, slippage, financing, and short-borrow constraints are omitted. Baseline and final annualization conventions differ; notebook “alpha” denotes excess-return calculations, not regression alpha. These competition-era limitations remain unchanged.

The original presentation also differed from the implementation: it stated a +0.5 short cutoff instead of −0.5, named 0.167 rather than 0.0 as the best-return threshold, and cited a 7% benchmark gain rather than 78.12%. Its claims of consistent underperformance and causal return attribution were not established by the implemented analysis. Results here follow the code and saved outputs.

## Reproduction

Saved notebooks can be viewed without data or credentials. Competition datasets, derived row-level CSVs, instructor materials, the presentation, and private backups are excluded from publication. Reproduction requires separately authorized local inputs.

From the repository root, install dependencies with Python 3.12+:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Place `prices.csv`, `sentiment_scores.csv`, and `prices_with_sentiment_and_position.csv` in a private data directory, then run:

```powershell
.\.venv\Scripts\python.exe scripts\verify_saved_results.py --data-dir "path\to\authorized\data"
```

The verifier uses temporary copies and the original calculation cells, blocks network connections, and requires no API key. Requirements record historical direct dependency versions; the completed verification used Python 3.13.15, pandas 3.0.5, and NumPy 2.5.3, rather than an exact recreation of the original environment.

For interactive use, run `.\.venv\Scripts\python.exe -m jupyterlab`. Open `notebooks/` and place authorized inputs alongside the notebooks. Part 2 writes the feature CSV consumed by part 3; preserve your input copies. Both notebooks contain SPY download cells, so use the verifier for offline reproduction rather than **Run All**.

Part 1 is optional historical API code. It requires `market_news.csv` and the `GOOGLE_API_KEY` process environment variable shown in `.env.example` (not loaded automatically). Running it makes Gemini calls and overwrites cached sentiment. Its legacy SDK is retained unchanged; current API compatibility and identical regenerated scores are not guaranteed.
