# AGENTS

Project: IT Integration Eindopdracht

- Runtime: Python 3.11+
- Platform: Microsoft Azure
- Goal: an automated integration system that gathers external public data daily, stores the raw payloads, communicates asynchronously, and delivers a formatted daily briefing by e-mail to a configurable list of recipients each morning at 07:00.

## Hard rules

- Never read, search, print, or otherwise access the contents of `.env` files or `local.settings.json`. Never create or modify them. `.env.example` is the safe placeholder file.
- Never hardcode credentials, connection strings, or API tokens. Load all secrets from environment variables, Azure Key Vault, or App Configuration.
- Always use the `grilling` skill for questions about the existing codebase or architecture; use `grill-me` for requirement discovery before the design is settled.
- Before starting a task, check the Skills section and use the applicable skill before consulting an MCP server. Use an MCP server only when it is relevant and needed for the task.
- Follow the [clean-code skill](.agents/skills/clean-code/SKILL.md) (Uncle Bob clean code) for clean code best practices whenever you create, modify, or review code or documentation.
- Unless the user explicitly says not to, use the [plan-making skill](.agents/skills/plan-making/SKILL.md) to make a concise implementation plan and get the user's approval before making changes. Save implementation plans under `docs/plans/` and remove the task's plan after the work is complete, unless the user asks to keep it. Keep a plan-only request's plan as its requested deliverable.
- When implementing a plan, tick off each step in the plan file (change `- [ ]` to `- [x]`) right after you finish that step, before you start the next one.
- Follow the [committing skill](.agents/skills/committing/SKILL.md) for every added file, deleted file, or significant change to an existing file. Handle each one separately: briefly tell the user what changed and why, draft a short imperative commit message, and ask for an explicit yes/no commit approval using the available button prompt. Wait for the answer before proceeding. A yes authorizes only that change's commit; stage only that change. A no means do not commit and continue only if the user otherwise wants the task to continue. Ask for explicit permission before making any change to GitHub Actions files.
- Read-only Git commands (`git status`, `git diff`, `git log`, `git show`, `git branch --list`, ...) are allowed without asking.
- Ask permission before any other Git command or Git-related action, including staging outside an approved commit, branching, pushing, or interacting with GitHub. Permission covers only the action that was asked about.
- The user is the sole author of every commit. Never add `Co-Authored-By` trailers or any other agent attribution to commit messages; commit exactly the approved message. Commits are in the name of r1046031, not in the name of the agent.

## Current status

The fetching, formatting and sending code exists and runs locally. The Azure triggers, Blob Storage and Service Bus code exists and is tested without Azure. A push to `main` tests and deploys it.

- `src/fetcher/clients/`: one client per source, all using the shared retry helper (`src/shared/http_retry.py`).
- `src/fetcher/briefing_builder.py`: gathers every source into one `DailyBriefing`; a failing source only marks its own section, with its reason in `DailyBriefing.failures`.
- `src/fetcher/briefing_gatherer.py`: connects the builder to the real sources; shared by the fetcher and the local commands.
- `function_app.py`: where Azure starts. Both Function Apps get the same code; `FUNCTION_APP_ROLE` (`fetcher` or `sender`) decides which blueprint is registered.
- `src/fetcher/timer_trigger.py` with `src/fetcher/briefing_fetcher.py`: the 06:45 timer and one fetcher run. A failing run still puts a message on the queue, with the failed step and public reason.
- `src/fetcher/message_publisher.py`: puts a `BriefingMessage` (`src/shared/models/message.py`) on the queue, scheduled for 07:00 Belgian time. The message never holds calendar data.
- `src/sender/queue_trigger.py` with `src/sender/briefing_sender.py`: the Service Bus trigger and one sender run. The stored copy of the mail shows that a message was already handled.
- `src/shared/blob_storage.py` with `src/shared/payload_store.py`: the files in the `payloads` container.
- `src/shared/azure_errors.py` and `src/shared/safe_errors.py`: no Azure error text or secret may leave a trigger, because Azure logs that error without redaction.
- `src/shared/advice/`: pure domain logic (clothing, rain, weather alerts, school weather comparison, hourly strip and weather icons, commute, line disruption filter, calendar merge, daylight, news selection, set release reminders, card availability).
- `src/shared/models/`: Pydantic payload models, with `DailyBriefing` as the full briefing.
- `src/shared/errors.py`: the exceptions. Only `public_reason` may be shown in an e-mail; the exception text is for the logs.
- `src/shared/settings.py`: loads the secret settings from environment variables: `Settings` for the sources, `EmailSettings` for the Gmail account and the recipients, and `AzureSettings` for storage and the queue, so making a briefing locally needs only the first.
- `src/shared/log_setup.py` with `src/shared/redacting_formatter.py`: logging that replaces the secret settings with `[redacted]`.
- `src/shared/constants/`: non-secret constants per topic (`timezone`, `schedule`, `commute`, `weather`, `email`, `meal_planner`). Source-specific constants live at the top of their client module.
- `src/shared/set_snapshot_store.py`: remembers seen Pokémon set IDs, in a local JSON file for the local commands and in Blob Storage for the fetcher.
- `src/sender/formatters/html_email_formatter.py` with `src/sender/templates/daily_briefing.html.j2`: renders the e-mail HTML.
- `src/sender/formatters/fallback_email_formatter.py`: renders a simple e-mail when the whole briefing fails; it uses no template, stylesheet or image file.
- Both formatters return an `EmailContent` (`src/shared/models/email.py`): subject, HTML, plain text, and inline images. The HTML refers to an image with `cid:`, because Gmail does not show `data:` URIs.
- `src/sender/channels/email_channel.py`: sends an `EmailContent` through Gmail SMTP. SMTP errors can quote addresses, so only their type or status code may be logged.
- `src/briefing_email.py`: makes the e-mail for a day, or the fallback e-mail when that fails; both commands below use it.
- `python -m src.preview_briefing [--date YYYY-MM-DD]`: builds the briefing, or the fallback e-mail when that fails, and writes it to `output/` with its images embedded.
- `python -m src.send_briefing [--date YYYY-MM-DD]`: sends that same e-mail to every address in `BRIEFING_RECIPIENTS`.
- `.github/workflows/deploy.yml`: on every push to `main`, runs `pytest` and then deploys the same code to both Function Apps. The README lists the GitHub variables and secrets it needs.

## Scope

This is a school assignment. The project owner handles everything outside the Python code: Azure resource setup, deployment, publishing, and cloud configuration. The agent only writes the Python code that makes up the briefing system (fetching, aggregating, formatting, and sending the mail or Teams message).

Not allowed (the owner does these):

- Deploying or publishing: `func azure functionapp publish`, `az` CLI commands, Docker image pushes, or any other release step.
- Creating or changing Azure resources: Service Bus, Blob Storage, Function Apps, Key Vault, App Configuration, and similar. This includes infrastructure-as-code (Bicep, Terraform, ARM templates).
- Writing CI/CD pipelines, GitHub Actions workflows, or deployment scripts. `.github/workflows/deploy.yml` was an approved exception (issue #8); changing it still needs explicit permission.
- Writing or changing `host.json`, `local.settings.json`, or other runtime and hosting configuration. Ask the owner if the code needs a new setting, and name the environment variable it expects.

If a task needs something outside the allowed list, stop and tell the owner what is needed instead of doing it.

## Target data flow (implemented)

1. The fetcher's timer trigger fires each morning.
2. The fetcher queries the source APIs and aggregates the results.
3. The fetcher saves the aggregated payload to Azure Blob Storage under a timestamped key.
4. The fetcher publishes an event message to Azure Service Bus.
5. The sender's Service Bus trigger receives the message, formats the briefing, and dispatches it to the destination (Teams Adaptive Card and/or email).

## Source and destination systems

Integrated sources:

- Calendars: three ICS feeds combined into one list: the school timetable (`SCHEDULE_ICS_URL`), extra school events (`APPLE_SCHOOL_EXTRA_CALENDAR`), and private events (`APPLE_CALENDAR_PRIVATE`). All three links are secrets and are never logged. Only the school timetable sets the commute.
- Weather: [WeatherAPI](https://www.weatherapi.com/) forecast (`WEATHERAPI_KEY`) for home, Brugge (rain, alerts, hourly strip, clothing advice, and sunrise/sunset for the daylight block). School, Kortrijk, is fetched only to add a notice when its temperature or rain/snow chance differs noticeably from home.
- Commute: [iRail NMBS API](https://docs.irail.be/) connections, plus the disturbances feed (`/disturbances/`, no key); only disruptions that name Brugge or Kortrijk are shown.
- Belgian news: Google News RSS, Belgium front page in Dutch.
- Tech news: [Tweakers](https://tweakers.net/) news RSS feed (`https://tweakers.net/feeds/nieuws.xml`, free, no key); only `tweakers.net` article links are kept.
- Theme park news: [Looopings](https://www.looopings.nl/) RSS feed (`https://www.looopings.nl/rss/`, trailing slash required, free, no key); one article: the newest editors' pick (`looopings:editorialTip`) from the last 24 hours, else the newest item.
- My Meal Planner API (school task): the public health endpoint (`https://ilonadefevere.com/api/health`, no key). An API that is down is a result to show (live, having problems, or not reachable), not a failing source.
- Pokémon sets: [TCGdex](https://tcgdex.dev/) GraphQL set list.
- Card alert: the Cardmarket public price guide file (Pokémon), watching Lotad (WCD05 DX 63).
- Cat of the day: [TheCatAPI](https://thecatapi.com/) random image search (no key); the mail links to the image URL.

Destination: e-mail through Gmail SMTP (`GMAIL_ADDRESS`, `GMAIL_APP_PASSWORD`), from a Google account used only for the briefing, to every address in `BRIEFING_RECIPIENTS` (separated by commas). The addresses are private: they are never logged, and recipients do not see each other.

## Workflow

Work is tracked with GitHub issues only, in [r1046031/Eindopdracht-IT-Integration](https://github.com/r1046031/Eindopdracht-IT-Integration/issues), and every new issue is added to the repository's GitHub project.

1. **Issue.** When asked to make an issue, follow the [issue-making skill](.agents/skills/issue-making/SKILL.md).
2. **Branch.** Work for an issue happens on a branch named `<issue number>-<short-slug>`, for example `12-teams-channel`. Creating or switching a branch needs explicit permission.
3. **`/start`.** Reads this file and plans the branch's issue with the plan-making skill ([.agents/commands/start.md](.agents/commands/start.md)).
4. **Implement.** Follow the approved plan; every change goes through the committing skill.
5. **`/end`.** Pushes the issue branch and opens one pull request into `main` that closes the issue ([.agents/commands/end.md](.agents/commands/end.md)). Typing `/end` is permission for exactly that push and that pull request. The user merges it.

Commands live in `.agents/commands`; the files in `.claude/commands` only point to them.

## Naming conventions

| Kind             | Convention                               | Example                  |
| ---------------- | ---------------------------------------- | ------------------------ |
| Module / package | `snake_case`                             | `weather_client.py`      |
| Class            | `PascalCase`                             | `WeatherClient`          |
| API client       | `<Name>Client` in `fetcher/clients`      | `NmbsClient`             |
| Formatter        | `<Name>Formatter` in `sender/formatters` | `AdaptiveCardFormatter`  |
| Channel          | `<Name>Channel` in `sender/channels`     | `TeamsChannel`           |
| Payload model    | plain noun in `shared/models`            | `DailyBriefing`          |
| Test file        | `test_<module>.py` in `tests/`           | `test_weather_client.py` |

## Skills

Agent skills live in `.agents/skills` and are pinned by `.agents/skills-lock.json`.

| Skill                    | Use for                                                                               |
| ------------------------ | ------------------------------------------------------------------------------------- |
| `grilling`               | Inspecting the codebase, tracing data flow, auditing architecture and secret handling |
| `grill-me`               | Requirement discovery and design decisions before implementation                      |
| `plan-making`            | Concise implementation plans and approval-gated work                                  |
| `issue-making`           | Drafting and creating a GitHub issue and adding it to the GitHub project              |
| `committing`             | Commit approval gate for every added, deleted, or significantly changed file          |
| `clean-code`             | Uncle Bob clean code and SOLID practices for Python code and documentation            |
| `azure-functions-python` | Function App v2 triggers, `function_app.py`, bindings, and app-setting names          |
| `python-api-client`      | Resilient fetcher clients: timeouts, retries, status handling, Pydantic validation    |
| `python-pytest`          | Unit/integration tests, fixtures, and mocking external APIs and Azure SDKs            |

## MCP Servers

MCP servers are configured in `.agents/plugins/project-mcp/mcp_config.json`. There is no root `.mcp.json` in this repository; treat the plugin config as the source of truth. Use them only when a skill does not cover the need.

- **Context7 (`context7`)**: real-time, version-specific documentation (Azure Functions Python v2, Azure Service Bus SDK, Azure Storage Blob, Pydantic, HTTP libraries). Query it to verify method signatures, parameter names, and configuration schemas whenever writing code for external libraries or cloud SDKs.
  - Command: `npx -y @upstash/context7-mcp`
  - Env: `CONTEXT7_API_KEY` (optional; empty placeholder in `.env.example`)
  - Remote alternative: `https://mcp.context7.com/mcp`
- **Fetch (`fetch`)**: converts external web pages to markdown (iRail docs, WeatherAPI schemas, timetable endpoints).
  - Command: `npx -y @modelcontextprotocol/server-fetch`
