---
name: safe-trade-execution
description: Design, review, or operate broker integrations and algorithmic trading execution with strict paper-first controls. Use for broker adapters, order routing, execution engines, or autonomous trading; do not treat a strategy signal as authorization for a live order.
---

# Safe Trade Execution

Default every new integration to simulation, testnet, or paper trading. Confirm the exact broker, account environment, market, instruments, timezone, and API documentation before writing provider-specific code.

Keep strategy, risk, and broker adapter separate. Validate every order against allowed symbols, quantity and notional caps, daily loss, open-position cap, order-rate cap, session hours, quote freshness, price bands, duplicate client order IDs, and stop policy. Reject closed when state, price, connectivity, or reconciliation is uncertain.

Live execution requires explicit user authorization for the named broker/account environment after paper results are reviewed. Never infer permission from a request to build or test a bot. Never place credentials in source, logs, prompts, notebooks, or Git. Provide a kill switch, idempotency, bounded retries, post-restart reconciliation, audit logs, alerts, and a documented rollback procedure.

Before a live-capable release, test disconnects, partial fills, duplicate events, reordering, stale quotes, rejected orders, exchange halts, process restarts, and broker/local position mismatch. Do not promise profitability or unattended safety.
