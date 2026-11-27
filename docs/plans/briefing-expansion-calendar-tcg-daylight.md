# Briefing expansion: Apple Calendar, Pokémon TCG, and daylight

Add four things to the morning briefing: the Apple Calendar replaces the school timetable feed, a sunrise/sunset block goes under the weather, a Pokémon set release section, and a card watchlist with Cardmarket prices.

## Agreed decisions

| Topic             | Decision                                                                                                                                                                                                                                                                                                      |
| ----------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Calendar          | Apple Calendar through an iCloud **public calendar link** (ICS). It replaces `SCHEDULE_ICS_URL`; the school timetable is already in the Apple Calendar                                                                                                                                                        |
| Daylight          | WeatherAPI `forecast.json` already returns `astro.sunrise` and `astro.sunset` for each day, so no extra API call is needed                                                                                                                                                                                    |
| TCG source        | [TCGdex](https://tcgdex.dev) REST API v2: free, no API key, Cardmarket prices in EUR                                                                                                                                                                                                                          |
| Card availability | TCGdex has **no stock or listing count**. Real-time Cardmarket stock needs the Cardmarket API, which private users can no longer get, so **live availability is left out**. Instead the briefing shows each card's daily Cardmarket prices, and "listed on Cardmarket" when TCGdex has Cardmarket data for it |

## Open questions (default used unless you say otherwise)

1. **Which calendar events are school lessons?** The commute planner needs the first lesson of the day. Default: two links, `SCHOOL_CALENDAR_ICS_URL` (the school calendar) and `PERSONAL_CALENDAR_ICS_URLS` (zero or more personal calendars, comma-separated). The first event of the school calendar drives the commute.
2. **Set release reminders:** default: show the set **every day** from 7 days before release, labelled "in 7 days" … "in 2 days", "**tomorrow**", and "**today**". The alternative is to show it only on the 7, 3, and 1 day marks.
3. **Holo prices:** default: show the standard price, and use the `-holo` fields when the standard ones are missing.

## Briefing rules

### Calendar

- Show all of today's events from all calendars in one list, sorted by start time: time, title, and location. All-day events go at the top as "All day".
- Mark school events, for example with a 🎓 icon. The commute still uses the first school event minus `CYCLING_BUFFER_MINUTES`.
- If there are no school events, skip the commute section and say "No classes today". Personal events are still shown.

### Daylight (under the weather section, for the home location)

- Sunrise and sunset in 24-hour time (convert WeatherAPI's `"07:42 AM"` format).
- Day length, for example "8 h 31 min of daylight".

### Pokémon sets

- **New set announced:** a set ID that was not in yesterday's saved snapshot → "New set announced: <name> (release <date>)".
- **Release reminder:** a set whose `releaseDate` is 0–7 days away → see open question 2.
- On the first run the snapshot does not exist yet. Then the client saves it and reports nothing, so the first briefing does not list every set ever made as "new".
- Note: TCGdex may add a set only shortly before its release, so "announced" means "new in TCGdex", not the official announcement date.

### Card watchlist

For each card in `CARD_WATCHLIST`: the card name and set, Cardmarket `low` ("from €X"), `trend`, `avg30`, and the date of the price data (`updated`). If TCGdex has no `pricing.cardmarket` data, show "No Cardmarket data".

## Implementation plan

1. [ ] **Settings:** in `src/shared/settings.py`, remove `SCHEDULE_ICS_URL` and add the new variables (see "Settings needed").
2. [ ] **Models:** add `CalendarEvent` (start, end, title, location, all-day flag, school flag; it replaces `Lesson`), `Daylight`, `TcgSet`, `SetReleaseNotice`, and `CardPrice` in `src/shared/models/`. Add `daylight`, `set_notices`, and `card_prices` to `DailyBriefing`.
3. [ ] **`CalendarClient`:** rename `ScheduleClient` to `src/fetcher/clients/calendar_client.py`. It reads several ICS links, changes `webcal://` to `https://`, expands recurring events, and returns today's events in `Europe/Brussels` time, marking the school calendar's events. Never log the links.
4. [ ] **Daylight in `WeatherClient`:** read `forecast.forecastday[0].astro.sunrise` and `.sunset` and convert them to 24-hour `time` values.
5. [ ] **`TcgdexClient`:** add `src/fetcher/clients/tcgdex_client.py` with:
   - `list_sets()` → `GET https://api.tcgdex.net/v2/en/sets` (ID and name only; this list has no `releaseDate`).
   - `get_set(set_id)` → `GET /v2/en/sets/{id}` (has `releaseDate` as `YYYY-MM-DD`).
   - `get_card(card_id)` → `GET /v2/en/cards/{id}`, reading `pricing.cardmarket` (`avg`, `low`, `trend`, `avg30`, `-holo` variants, `updated`, `unit`).
   - Timeouts, retries, Pydantic validation, and a generic `User-Agent`, following the `python-api-client` skill.
6. [ ] **Set snapshot store:** add a `SetSnapshotStore` interface in `src/shared/` and a local JSON file implementation (`output/state/tcg_sets.json`) that stores `{set_id: releaseDate}`. A Blob Storage implementation can replace it later without changing the logic. To keep the number of calls low, call `get_set()` only for new set IDs and for sets whose saved release date is still in the future.
7. [ ] **Domain logic:** add `src/shared/advice/set_release_tracker.py` (new sets and release reminders from snapshot + today; pure functions) and `src/shared/advice/daylight_calculator.py` (day length).
8. [ ] **Formatter and template:** in `HtmlEmailFormatter`, replace the schedule section with a calendar section, add daylight under the weather, and add a "Pokémon TCG" section with set notices and a card price table. Leave out a section when there is nothing to show (no notices, empty watchlist).
9. [ ] **Preview entry point:** connect the new clients in `src/preview_briefing.py`. If one source fails, only that section shows "unavailable".
10. [ ] **Tests:** add or update `test_calendar_client.py` (several feeds, `webcal://`, all-day, recurring, and multi-day events, no school events), `test_weather_client.py` (astro parsing, including `"12:05 AM"` / `"12:30 PM"`), `test_tcgdex_client.py` (sets, card with and without pricing, HTTP errors), `test_set_release_tracker.py` (first run, new set, each day boundary 0/1/3/7/8, past sets), `test_daylight_calculator.py`, and `test_html_email_formatter.py`. Mock all HTTP calls with recorded sample payloads.
11. [ ] **Verify:** run `pytest`, then run the preview with real settings and check the HTML by eye.

## Settings needed (the owner sets these; the agent never reads or writes `.env`)

| Variable                     | Example                                           | Secret              |
| ---------------------------- | ------------------------------------------------- | ------------------- |
| `SCHOOL_CALENDAR_ICS_URL`    | iCloud public link of the school calendar         | Yes (private link)  |
| `PERSONAL_CALENDAR_ICS_URLS` | comma-separated iCloud public links, may be empty | Yes (private links) |
| `CARD_WATCHLIST`             | `swsh3-136,sv03.5-199` (TCGdex card IDs)          | No                  |
| `TCGDEX_LANGUAGE`            | `en`                                              | No                  |

`SCHEDULE_ICS_URL` is no longer used. TCGdex and the WeatherAPI astronomy data need no new key.

## Constraints and guidance

- Follow the best practices and hard rules in `AGENTS.md`. There is no `ARCHITECTURE.md` yet.
- Use the `clean-code`, `python-api-client`, and `python-pytest` skills. Use Context7 only to check `httpx`, `icalendar`, and `recurring-ical-events` signatures, and Fetch only for the TCGdex and WeatherAPI response schemas.
- No Azure triggers, Blob Storage, Service Bus, or sending logic in this plan.
- Never hardcode or log the calendar links.
- Each added file or significant change gets its own commit approval, following the `committing` skill.
