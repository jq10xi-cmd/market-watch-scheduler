# Market Watch Scheduler

Public GitHub Actions schedules for the private [market-watch](https://github.com/jq10xi-cmd/market-watch) repo.

GitHub is not delivering `schedule` events inside that private repository. This public repo owns the cron timers and starts each Market Watch workflow with `workflow_dispatch`.

## Secret

Repository secret `MARKET_WATCH_PAT` must be a GitHub token with access to `jq10xi-cmd/market-watch` and the `workflow` scope.
