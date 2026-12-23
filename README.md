# IT Integration Final Project

Repository for the IT Integration final assignment: an automated integration system that gathers public external data daily, stores the raw payloads, communicates asynchronously, and delivers a formatted daily briefing to a specific e-mail address each morning at 07:00.

## Current status

| Part | Status |
|---|---|
| Fetching every source | Done, runs locally |
| Aggregating into one `DailyBriefing` | Done; a failing source only marks its own section, with the reason |
| Advice logic (clothing, rain, weather alerts, school weather comparison, hourly strip, commute, daylight, news, sets, card) | Done |
| HTML e-mail formatting | Done (Jinja2 template, light and dark mode) |
| Fallback e-mail when the whole briefing fails | Done, used by the local preview |
| Local preview | Done: `python -m src.preview_briefing` |
| Azure timer and Service Bus triggers | Not yet |
| Raw payload storage in Blob Storage | Not yet (the set snapshot is a local JSON file for now) |
| Publishing to and receiving from Service Bus | Not yet |
| Sending the e-mail and/or Teams message | Not yet |

## Source and destination systems

### Sources (integrated)

| Briefing section | Source |
|---|---|
| Weather for home (Brugge): forecast, hourly strip, rain periods, alerts, clothing advice | [WeatherAPI](https://www.weatherapi.com/) forecast |
| School weather notices (Kortrijk), only when it differs noticeably from home | WeatherAPI forecast |
| Daylight (sunrise and sunset) | WeatherAPI astronomy data |
| Calendar | Three ICS feeds: school timetable, extra school events, private events |
| Commute (only on school days) | [iRail NMBS API](https://docs.irail.be/) connections and disturbances on the Brugge–Kortrijk line |
| Belgian news | Google News RSS, Belgium front page in Dutch |
| Tech news | [Tweakers](https://tweakers.net/) news RSS feed (free, no key) |
| Theme park news (one article, editors' pick first) | [Looopings](https://www.looopings.nl/) RSS feed (free, no key) |
| New Pokémon sets | [TCGdex](https://tcgdex.dev/) GraphQL set list |
| Card alert (Lotad, WCD05 DX 63) | Cardmarket public price guide |
| Cat of the day | [TheCatAPI](https://thecatapi.com/) random image |

### Destination (not integrated yet)

| Channel | Options |
|---|---|
| E-mail | Outlook through Microsoft Graph, or SMTP |

## Target data flow

1. The fetcher's timer trigger fires each morning.
2. The fetcher queries the source APIs and aggregates the results.
3. The fetcher saves the aggregated payload to Azure Blob Storage under a timestamped key.
4. The fetcher publishes an event message to Azure Service Bus.
5. The sender's Service Bus trigger receives the message, formats the briefing, and dispatches it to e-mail and/or Teams.

Steps 2 and the formatting part of step 5 exist today; the rest is still to be built.

## Getting started

Requires Python 3.11 or newer.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and fill in the values (see [Configuration](#configuration)). Then build a preview:

```powershell
python -m src.preview_briefing                    # today
python -m src.preview_briefing --date 2026-12-22  # a specific day
```

The briefing is written to `output/briefing-<date>.html`. If it cannot be made, that file holds a simple fallback e-mail with the error instead. Run the tests with:

```powershell
pytest
```

The tests use fixtures and mocked HTTP responses; they need no network access or secrets.

## Configuration

Secrets are only read from environment variables (`src/shared/settings.py`); none are hardcoded. Non-secret constants live per topic in `src/shared/constants/` or at the top of their client module.

| Variable | Purpose |
|---|---|
| `WEATHERAPI_KEY` | WeatherAPI key |
| `SCHEDULE_ICS_URL` | School timetable ICS link; the only feed that sets the commute |
| `APPLE_SCHOOL_EXTRA_CALENDAR` | Extra school events ICS link |
| `APPLE_CALENDAR_PRIVATE` | Private events ICS link |
| `CONTEXT7_API_KEY` | Optional; only used by documentation tooling |

The calendar links are secret capability URLs and are never logged. Never commit `.env` or `local.settings.json`.

## Repository layout

| Path | Purpose |
|---|---|
| `src/fetcher/clients/` | One client per source, all using the shared retry helper (`src/shared/http_retry.py`) |
| `src/fetcher/briefing_builder.py` | Gathers every source into one `DailyBriefing` |
| `src/shared/advice/` | Pure domain logic: clothing, rain, weather alerts, school weather comparison, hourly strip, commute, line disruption filter, calendar merge, daylight, news selection, set releases, card availability |
| `src/shared/models/` | Pydantic payload models |
| `src/shared/constants/` | Non-secret constants per topic (`timezone`, `commute`, `weather`) |
| `src/shared/settings.py` | Loads secrets from environment variables |
| `src/shared/redacting_formatter.py` | Log formatter that replaces secrets with `[redacted]` |
| `src/shared/set_snapshot_store.py` | Remembers seen Pokémon set IDs |
| `src/sender/formatters/` | `HtmlEmailFormatter`, which renders the e-mail HTML, and `FallbackEmailFormatter`, which renders a simple e-mail when the briefing fails |
| `src/sender/templates/` | Jinja2 template, stylesheet, and image assets |
| `src/preview_briefing.py` | Local entry point that writes the briefing to `output/` |
| `tests/` | Pytest suite with JSON and ICS fixtures |
| `docs/plans/` | Implementation plans |
| `AGENTS.md` | Hard rules, scope, workflow, and naming conventions |
| `.agents/` | Agent skills, commands, and MCP server configuration |

## Scope

This is a school assignment. The code in this repository covers fetching, aggregating, formatting, and delivering the briefing. The project owner handles Azure resource setup, deployment, publishing, and cloud configuration, so the repository contains no infrastructure-as-code, hosting configuration, CI/CD pipelines, or deployment scripts.
