# Market Watch scheduler

Public cron entrypoint for the private [market-watch](https://github.com/jq10xi-cmd/market-watch) repo.

GitHub does not reliably deliver `schedule` events to many small workflows. This repo runs **one** workflow every 5 minutes (`Dispatch Due Market Watch Jobs`), which starts the private workflows that are due:

| Private workflow | UTC schedule |
| --- | --- |
| Refresh Market Watch | `:03,:13,:23,:33,:43,:53` every hour |
| Keep Market Watch Online | `:05,:15,:25,:35,:45,:55` every hour |
| Refresh News | `:18` every hour |
| Refresh Calendar | `11:17` daily |
| Refresh Bonds | `23:33` daily |
| Append StockWe Sectors | `04:19` daily |
| Refresh Pre-Market | `:07,:17,:27,:37,:47,:57` at 11–14 UTC, weekdays |

Secret required: `MARKET_WATCH_PAT` with `workflow` scope on `jq10xi-cmd/market-watch`.
