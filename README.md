# Lotad's News Letter

This is my final project for the IT Integration course. The assignment is to build an automated system that gathers public data from external sources every day, stores that data, lets its parts communicate asynchronously, and delivers the result as a formatted daily briefing.

My version is **Lotad's News Letter**: a personal newsletter that arrives by e-mail every morning at 07:00 Belgian time, for everyone on a configurable list of recipients. It contains:

- **Weather:** the forecast for Brugge with an hourly strip, rain periods, weather alerts, and sunrise and sunset. It also says when the weather at school in Kortrijk is noticeably different.
- **What to wear:** clothing advice for the day, and for running.
- **Today:** the events from my school and private calendars.
- **Commute:** on school days, which train to take to be on time, with backups and disruptions on the line.
- **News:** Belgian news, tech news, and one theme park article.
- **API App task:** whether the API of my other school project, My Meal Planner, is live.
- **Pokémon sets:** newly listed sets, and sets that come out within a week. Only shown when there are any.
- **Cat of the day:** a random cat picture.
- **Card alert:** a banner at the top when a Lotad card I am looking for is for sale on Cardmarket.

When one source fails, only its own part of the mail shows an error. When the whole briefing fails, a simple fallback e-mail with the reason is sent instead.

## Current status

| Part | Status |
|---|---|
| Fetching every source | Done, runs locally |
| Aggregating into one `DailyBriefing` | Done; a failing source only marks its own section, with the reason |
| Advice logic (clothing, rain, weather alerts, school weather comparison, hourly strip, commute, daylight, news, sets, card) | Done |
| HTML e-mail formatting | Done (Jinja2 template, light and dark mode) |
| Fallback e-mail when the whole briefing fails | Done, used by the preview and the send command |
| Local preview | Done: `python -m src.preview_briefing` |
| Sending the e-mail through Gmail | Done, by hand: `python -m src.send_briefing` |
| Azure timer and Service Bus triggers | Code done and tested without Azure |
| Briefing and set snapshot in Blob Storage | Code done and tested without Azure; the local commands keep the set snapshot in a JSON file |
| Publishing to and receiving from Service Bus | Code done and tested without Azure |
| Testing and deploying on every push to `main` | Workflow written; see [Deployment](#deployment) |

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
| API App task (whether the My Meal Planner API is live) | [My Meal Planner](https://ilonadefevere.com) public health endpoint (no key) |
| New Pokémon sets | [TCGdex](https://tcgdex.dev/) GraphQL set list |
| Card alert (Lotad, WCD05 DX 63) | Cardmarket public price guide |
| Cat of the day | [TheCatAPI](https://thecatapi.com/) random image |

### Destination (integrated)

| Channel | Service |
|---|---|
| E-mail | Gmail SMTP (`smtp.gmail.com`, port 587, STARTTLS), from a Google account used only for the briefing |

## Data flow in Azure

1. The fetcher's timer starts at 06:45 Belgian time.
2. The fetcher queries the source APIs and aggregates the results.
3. The fetcher saves the briefing as JSON in the `payloads` container.
4. The fetcher puts a message on the Service Bus queue. The queue holds it back until 07:00 Belgian time.
5. The sender's Service Bus trigger receives the message, loads the briefing, formats it, sends it by e-mail, and keeps a copy of the mail in the `payloads` container.

Both Function Apps get the same code. `function_app.py` turns on only the trigger that matches the `FUNCTION_APP_ROLE` setting.

**Time zone.** Azure runs the timer in UTC, so it fires at 04:45 and 05:45 UTC. The fetcher only continues when it is between 06:00 and 07:00 in Belgium, which is one of the two in both summer and winter. This also holds for a run that is started by hand.

**Stored files.** The times in the names are in UTC:

| Name in the `payloads` container | Content |
|---|---|
| `briefings/<day>/<time>.json` | The briefing |
| `emails/<day>/<time>.html` | A copy of the mail that was sent |
| `state/tcg_sets.json` | The Pokémon set IDs that were seen before |

**The message** holds the day, the time of the run, and the name of the stored briefing. It never holds the briefing itself, because that contains calendar data.

**When something fails:**

- When the fetcher cannot make or save the briefing, the message holds the failed step and a reason that is safe to show, and the sender mails the fallback e-mail.
- When an Azure setting is missing or the queue cannot be reached, no message can be sent, so there is no mail. The reason is in the logs.
- When the sender fails, Service Bus delivers the message again, until the queue's delivery limit is reached. A mail that was already sent is not sent twice.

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

The briefing is written to `output/briefing-<date>.html`. If it cannot be made, that file holds a simple fallback e-mail with the error instead.

To send the briefing, or the fallback e-mail, set the two Gmail variables and `BRIEFING_RECIPIENTS`, and run:

```powershell
python -m src.send_briefing                       # today
python -m src.send_briefing --date 2026-12-22     # a specific day
```

The mail goes to every address in `BRIEFING_RECIPIENTS`; the recipients do not see each other's address. The Gmail account itself only gets it when it is on that list. When sending fails, the reason is in the log output and the exit code is 1. Run the tests with:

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
| `GMAIL_ADDRESS` | Address of the Gmail account that sends the briefing; the preview does not need it |
| `GMAIL_APP_PASSWORD` | [App password](https://support.google.com/accounts/answer/185833) of that account (needs 2-Step Verification); the preview does not need it |
| `BRIEFING_RECIPIENTS` | One or more e-mail addresses that get the briefing, separated by commas, for example `first@example.com,second@example.com`; the preview does not need it |
| `CONTEXT7_API_KEY` | Optional; only used by documentation tooling |

These are only needed in Azure; the local commands work without them:

| Variable | Function App | Purpose |
|---|---|---|
| `FUNCTION_APP_ROLE` | Both | `fetcher` or `sender`: which trigger this app runs |
| `PAYLOAD_STORAGE_CONNECTION_STRING` | Both | Connection string of the storage account |
| `PAYLOAD_CONTAINER_NAME` | Both | Name of the container for the briefings |
| `SERVICE_BUS_CONNECTION_STRING` | Both | Connection string of the queue; the fetcher may only send, the sender may only receive |
| `SERVICE_BUS_QUEUE_NAME` | Both | Name of the queue |

In Azure the fetcher also needs the WeatherAPI key and the three calendar links, and the sender needs the two Gmail variables and `BRIEFING_RECIPIENTS`.

The calendar links are secret capability URLs and are never logged. The connection strings and the keys inside them are kept out of the logs too, and so are the recipients' addresses. Never commit `.env` or `local.settings.json`.

## Deployment

The workflow in `.github/workflows/deploy.yml` runs on every push to `main`, which includes merged pull requests:

1. It installs the dependencies on Python 3.11 and runs `pytest`. When a test fails, nothing is deployed.
2. It deploys the same code to both Function Apps. Azure installs the packages from `requirements.txt`, and the files in `.funcignore` are left out.

The Function Apps from `infra/` must exist first. The workflow also needs these settings in GitHub, under **Settings > Secrets and variables > Actions**:

| Name | Kind | Value |
|---|---|---|
| `FETCHER_FUNCTION_APP_NAME` | Variable | Name of the fetcher's Function App |
| `SENDER_FUNCTION_APP_NAME` | Variable | Name of the sender's Function App |
| `FETCHER_PUBLISH_PROFILE` | Secret | Full content of the fetcher's publish profile |
| `SENDER_PUBLISH_PROFILE` | Secret | Full content of the sender's publish profile |

To get a publish profile, open the Function App in the Azure portal and choose **Get publish profile** on the overview page. This needs **SCM Basic Auth Publishing Credentials** to be on, under **Settings > Configuration**. The file holds a password, so never commit it. After resetting a publish profile, update its GitHub secret too.

## Repository layout

| Path | Purpose |
|---|---|
| `function_app.py` | Where Azure starts; turns on the trigger of the fetcher or the sender |
| `src/fetcher/timer_trigger.py`, `src/fetcher/briefing_fetcher.py` | The fetcher's timer and one run of the fetcher |
| `src/fetcher/message_publisher.py` | Puts the message on the queue |
| `src/fetcher/clients/` | One client per source, all using the shared retry helper (`src/shared/http_retry.py`) |
| `src/fetcher/briefing_builder.py` | Gathers every source into one `DailyBriefing` |
| `src/fetcher/briefing_gatherer.py` | Connects the builder to the real sources |
| `src/shared/advice/` | Pure domain logic: clothing, rain, weather alerts, school weather comparison, hourly strip, commute, line disruption filter, calendar merge, daylight, news selection, set releases, card availability |
| `src/shared/models/` | Pydantic payload models |
| `src/shared/constants/` | Non-secret constants per topic (`timezone`, `schedule`, `commute`, `weather`, `email`) |
| `src/shared/settings.py` | Loads the settings from environment variables |
| `src/shared/log_setup.py`, `src/shared/redacting_formatter.py` | Logging that replaces secrets with `[redacted]` |
| `src/shared/blob_storage.py`, `src/shared/payload_store.py` | Reads and writes the files in Blob Storage |
| `src/shared/azure_errors.py`, `src/shared/safe_errors.py` | Keep secrets out of the errors Azure raises and logs |
| `src/shared/set_snapshot_store.py` | Remembers seen Pokémon set IDs, in a local file or in Blob Storage |
| `src/sender/queue_trigger.py`, `src/sender/briefing_sender.py` | The sender's Service Bus trigger and one run of the sender |
| `src/sender/formatters/` | `HtmlEmailFormatter`, which renders the e-mail HTML, and `FallbackEmailFormatter`, which renders a simple e-mail when the briefing fails |
| `src/sender/templates/` | Jinja2 template, stylesheet, and image assets |
| `src/sender/channels/` | `EmailChannel`, which sends a finished e-mail through Gmail |
| `src/briefing_email.py` | Makes the e-mail: the briefing, or the fallback when that fails |
| `src/preview_briefing.py` | Local entry point that writes the briefing to `output/` |
| `src/send_briefing.py` | Local entry point that sends the briefing |
| `src/command_line.py` | The `--date` option both entry points share |
| `infra/` | OpenTofu files that describe the Azure resources |
| `.github/workflows/deploy.yml` | Tests the code and deploys it to both Function Apps |
| `tests/` | Pytest suite with JSON and ICS fixtures |
| `docs/plans/` | Implementation plans |
| `AGENTS.md` | Hard rules, scope, workflow, and naming conventions |
| `.agents/` | Agent skills, commands, and MCP server configuration |

## Image credits

The pixel sprites in `src/sender/templates/assets/` are enlarged copies from these projects:

| Sprite | Source |
|---|---|
| Castform, Zeraora, Rotom, Cyclizar, Pelipper, Snorlax, Pikachu, Meowth | [PokeAPI sprites](https://github.com/PokeAPI/sprites) |
| Sleeping Umbreon | [PMD SpriteCollab](https://github.com/PMDCollab/SpriteCollab) |

Pokémon and its characters belong to Nintendo, Creatures Inc. and GAME FREAK inc.

## Scope

This is a school assignment. The code in this repository covers fetching, aggregating, formatting, and delivering the briefing. The project owner handles Azure resource setup, cloud configuration, the files in `infra/`, and the GitHub settings that the deployment needs.
