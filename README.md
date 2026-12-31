# cron-heartbeat-kit

Dead-man's-switch monitoring for cron jobs via [Healthchecks.io](https://healthchecks.io):
if a job silently stops running, you get alerted — instead of finding out
weeks later. Built for estates of dozens of crons (agent operators, homelabs,
small fleets) where "the job just stopped" is the most common failure.

## Pieces

- **`hc_ping.py`** — silent-fail ping helper. Wire it at the end of a job:
  `hc_ping.py <job-id>` on success, `hc_ping.py <job-id> fail` on failure,
  `hc_ping.py <job-id> start` at the beginning for runtime monitoring.
  It never blocks or fails the calling job (exit 0), never retries, and
  does nothing for unwired job ids — so you can wire calls first and
  create checks later.
- **`healthchecks_setup.py`** — creates checks from `checks.json`
  (see `checks.example.json`), idempotent by check name. Supports cron
  schedules with timezones, and `"paused": true` for disabled jobs so
  their checks exist but don't alert. Writes ping URLs to `pings.json`
  with mode 600.

## Quick start

```sh
cp checks.example.json checks.json   # edit: your jobs, periods, schedules
HC_API_KEY=... python3 healthchecks_setup.py
# end of each cron job:
python3 hc_ping.py nightly-backup
```

`HC_PINGS_FILE` overrides the ping-file location for `hc_ping.py`.

## Security

Ping URLs are bearer secrets — anyone holding one can fake a heartbeat.
Keep `pings.json` at mode 600, out of git, and never print it. The API
key is read from the environment and never logged. `pings.example.json`
is fictional.

## Tests

```sh
python3 -m unittest discover tests
```

Standard library only. MIT licensed.
