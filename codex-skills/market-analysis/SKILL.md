---
name: market-analysis
description: Analyze OHLCV market data, technical charts, and quantitative trading hypotheses with reproducible backtests. Use for market-reading, indicator, chart, signal, or strategy-evaluation requests; do not use to place orders.
---

# Market Analysis

Work from timestamped data with a named source, timezone, market session, symbol mapping, and adjustment policy. State when the data is delayed, incomplete, synthetic, or unverified.

Separate observation, hypothesis, test, and decision. Prevent look-ahead bias, survivorship bias, leakage, and indicator repainting. Use chronological train/validation/test splits or walk-forward evaluation. Include commissions, spread, slippage, latency assumptions, rejected fills, and position sizing.

Report at least trade count, net return after costs, maximum drawdown, profit factor, hit rate, payoff ratio, exposure, and out-of-sample period. Show sensitivity to reasonable parameter changes; flag a result that depends on a narrow optimum.

Charts must label instrument, timeframe, timezone, session, data range, indicators, entries, exits, and costs. Do not convert a backtest into a claim of future profit or personalized investment advice.
