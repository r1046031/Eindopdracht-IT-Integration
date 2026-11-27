# Daily briefing content (local HTML preview)

Build the content of the morning briefing (weather, clothing advice, school schedule, and train commute) and write it to a local HTML file. Sending the e-mail, Blob Storage, Service Bus, and Azure triggers are out of scope for this plan.

## Agreed decisions

| Topic | Decision |
|---|---|
| Units | Celsius, km/h, 24-hour times, timezone `Europe/Brussels` |
| Weather | WeatherAPI forecast for **home (Brugge)** in the morning and **Kortrijk** during the school day |
| Schedule | Personal iCal/ICS export URL from the school timetable |
| Commute | iRail API, Brugge → Kortrijk, arrive at least **30 min** before the first class (cycling buffer) |
| Output | One HTML file per day, the same HTML the e-mail will use later |

## Briefing rules

### Running outfit (based on the daily feels-like temperature)

| Feels like | Outfit |
|---|---|
| > 15 °C | T-shirt and shorts |
| 10–15 °C | Long pants and a long-sleeved shirt; add a running sweater when it is windy (wind ≥ 20 km/h) or cloudy (cloud cover ≥ 70 %) |
| 5–10 °C | Long pants and a sweater or long-sleeved shirt |
| < 5 °C | Long pants, a woollen long sweater or a thermal shirt with a thin sweater, beanie optional |

### Going-outside outfit (proposal, please confirm or adjust)

| Feels like | Jacket |
|---|---|
| > 20 °C | No jacket |
| 15–20 °C | Summer jacket or none |
| 10–15 °C | Interseason jacket |
| 5–10 °C | Interseason jacket, or a winter jacket when windy (≥ 20 km/h) |
| < 5 °C | Winter jacket, beanie and gloves optional |

If the chance of rain during the commute or school hours is 50 % or more, add "take a rain jacket" (or rain trousers on the bike when it is above 2 mm).

### Commute

1. Read the first lesson of the day from the ICS feed.
2. Target arrival in Kortrijk = first lesson start − 30 min (for example, class at 08:45 → arrive by 08:15).
3. Ask iRail for connections Brugge → Kortrijk that arrive by the target time, and show the latest one that is on time plus one earlier backup train.
4. Show the departure time, arrival time, platform, current delay, and cancellations when iRail reports them.
5. If there are no lessons today, skip the commute section and say "No classes today".

## Implementation plan

1. [ ] **Project skeleton**: create `src/fetcher/clients/`, `src/sender/formatters/`, `src/shared/models/`, `tests/`, and `requirements.txt` (`httpx`, `pydantic`, `icalendar`, `recurring-ical-events`, `jinja2`, `pytest`). Add `output/` to `.gitignore`.
2. [ ] **Settings**: add `src/shared/settings.py` to load every value from environment variables and fail with a clear message when a required one is missing (see "Settings needed").
3. [ ] **Models**: add `WeatherReport`, `Lesson`, `TrainConnection`, and `DailyBriefing` as Pydantic models in `src/shared/models/`.
4. [ ] **`WeatherClient`**: add `src/fetcher/clients/weather_client.py`. It calls WeatherAPI `forecast.json` (1 day, alerts on) for each location, with a timeout, retries, and validated responses. It returns min/max/feels-like temperature, wind, cloud cover, hourly chance of rain, and alerts.
5. [ ] **`ScheduleClient`**: add `src/fetcher/clients/schedule_client.py`. It downloads the ICS feed, expands recurring events, and returns today's lessons (time, course, room) in `Europe/Brussels` time.
6. [ ] **`NmbsClient`**: add `src/fetcher/clients/nmbs_client.py`. It calls iRail `/connections/` with `timesel=arrival`, `format=json`, and a generic `User-Agent`.
7. [ ] **Domain logic**: add `src/shared/advice/clothing_advisor.py` (the running and going-outside rules above) and `src/shared/advice/commute_planner.py` (target arrival and train choice). These are pure functions with no I/O, so they are easy to test.
8. [ ] **`HtmlEmailFormatter`**: add `src/sender/formatters/html_email_formatter.py` and a Jinja2 template that renders `DailyBriefing` as e-mail-safe HTML (inline CSS, table layout) with the sections: weather (home and Kortrijk), what to wear, what to wear when running, schedule, and commute.
9. [ ] **Preview entry point**: add `src/preview_briefing.py`. It fetches all sources, builds a `DailyBriefing`, and writes `output/briefing-YYYY-MM-DD.html`. If one source fails, that section shows "unavailable" instead of stopping the whole briefing.
10. [ ] **Tests**: add `tests/test_clothing_advisor.py`, `tests/test_commute_planner.py`, `tests/test_weather_client.py`, `tests/test_schedule_client.py`, `tests/test_nmbs_client.py`, and `tests/test_html_email_formatter.py`. The HTTP calls are mocked and use recorded sample payloads, with edge cases for each temperature boundary, no lessons, no matching train, cancelled trains, and API errors.
11. [ ] **Verify**: run `pytest`, then run the preview with real settings and open the HTML in a browser to check today's briefing by eye.

## Settings needed (the owner sets these; no `.env` reading or writing by the agent)

| Variable | Example | Secret |
|---|---|---|
| `WEATHERAPI_KEY` | API key from weatherapi.com (free plan) | Yes |
| `SCHEDULE_ICS_URL` | personal timetable export link | Yes (it is a private link) |
| `HOME_LOCATION` | `Brugge` | No |
| `SCHOOL_LOCATION` | `Kortrijk` | No |
| `HOME_STATION` | `Brugge` | No |
| `SCHOOL_STATION` | `Kortrijk` | No |
| `CYCLING_BUFFER_MINUTES` | `30` | No |

iRail needs no API key.

## Constraints and guidance

- Follow the best practices and hard rules in `AGENTS.md`. There is no `ARCHITECTURE.md` yet.
- Use the `clean-code`, `python-api-client`, and `python-pytest` skills. Use Context7 only to check `httpx`, `icalendar`, `recurring-ical-events`, and `jinja2` signatures, and Fetch only for the WeatherAPI and iRail response schemas.
- No Azure triggers, `function_app.py`, Blob Storage, Service Bus, or sending logic in this plan.
- Never hardcode secrets, and do not log the ICS URL or the API key.
- Each added file or significant change gets its own commit approval, following the `committing` skill.
