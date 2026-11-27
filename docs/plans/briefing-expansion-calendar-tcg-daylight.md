# Briefing expansion: calendar, daylight, news, Pokémon sets, and Lotad alert

Add five things to the morning briefing:

1. Three calendars combined into one list: the school timetable, extra school events, and private events.
2. A sunrise/sunset block goes under the weather.
3. A news section: top 3 Belgian news and top 3 tech news of the last 24 hours.
4. A Pokémon set section: new sets and sets releasing soon.
5. An availability alert for one hard-to-find card: Lotad (WCD05 DX 63).

## Agreed decisions

| Topic            | Decision                                                                                                                                                                                                 |
| ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Calendars        | **Three separate ICS feeds**, combined into one list for the mail: the school timetable (`SCHEDULE_ICS_URL`, already in use), extra school events (`APPLE_SCHOOL_EXTRA_CALENDAR`, iCloud public link), and private events (`APPLE_CALENDAR_PRIVATE`, iCloud public link). All three links are treated as secrets (see "Calendar link risks") |
| Calendar failure | A feed that fails does not block the others: the list shows the events of the feeds that worked, plus "<calendar name> unavailable" |
| Commute trigger  | **Only the school timetable** (`SCHEDULE_ICS_URL`) sets the commute: its first timed event of the day with a location. Events from `APPLE_SCHOOL_EXTRA_CALENDAR` and `APPLE_CALENDAR_PRIVATE` never trigger the train logic |
| Event details    | Title and time range (start–end, or "All day") are what matter. Location is **optional**: shown when present, left out when empty. Most extra school and private events have no location |
| Daylight         | WeatherAPI `forecast.json` already returns `astro.sunrise` and `astro.sunset`, so no extra API call is needed                                                                                            |
| Belgian news     | **Google News RSS**, Belgium front page in Dutch. Top 3 from the last 24 hours, in Google's order (Google's ranking stands in for "most clicked"; click counts are not published anywhere for free)         |
| Tech news        | **Hacker News** through the Algolia search API, in English for now. Top 3 by points from the last 24 hours                                                                                                |
| Pokémon sets     | **TCGdex** GraphQL: new sets and sets releasing in the next 7 days                                                                                                                                       |
| Lotad alert      | **Cardmarket's public price guide file**, product `871525` = Lotad (WCD05 DX 63), World Championship Deck 2005. Availability only, no price alert; the lowest price is shown inside the alert               |
| Lotad alert days | Shown **every day while it is in stock**, as a 🔔 line at the top of the mail. Nothing on other days. No saved state needed                                                                              |
| Cost             | All sources are free and need no API key or account                                                                                                                                                      |

## Sources (all checked live on 2026-11-27)

### Google News RSS (Belgian news)

- `GET https://news.google.com/rss?hl=nl&gl=BE&ceid=BE:nl`
- RSS items have `title` (ends with ` - <source>`), `link` (a Google News redirect link), `pubDate`, and `source`. Sources seen: HLN, Nieuwsblad, HBVL, VRT.
- Unofficial feed: no published quota and no SLA. One call per day.

### Hacker News (tech news)

- `GET https://hn.algolia.com/api/v1/search?tags=story&numericFilters=created_at_i>{now - 24h}&hitsPerPage=3`
- One call returns the stories of the last 24 hours, highest `points` first. Fields: `title`, `url`, `points`, `num_comments`, `objectID`.
- `url` is missing for "Ask HN" posts. Then link to `https://news.ycombinator.com/item?id={objectID}`.
- Fallback if the result is not sorted by points: sort the hits by `points` in Python (ask for more hits, for example 20).

### TCGdex (Pokémon sets)

- `POST https://api.tcgdex.net/v2/graphql` with `{ sets { id name releaseDate } }` returns all ~221 sets with `releaseDate` (`YYYY-MM-DD`) in **one call**. The REST list `GET /v2/en/sets` has no `releaseDate`.
- Date range filters (`releaseDate=gt:…`) do not work on sets. Filter in Python.
- TCGdex usually adds a set around its release. The newest English set is `me06` Delta Reign (2026-11-06), and no future sets are listed right now. So "releasing soon" will often be empty; that is expected.

### Cardmarket price guide (Lotad alert)

- `GET https://downloads.s3.cardmarket.com/productCatalog/priceGuide/price_guide_6.json` (`6` = Pokémon). About 16 MB, refreshed **once a day**.
- Shape: `{"version": 1, "createdAt": "...", "priceGuides": [{"idProduct": 871525, "avg": 20, "low": null, "trend": 18.62, ...}]}`.
- `low` is the lowest price of the offers **currently for sale**. `low` is `null` when nobody sells the card. So: `low` has a value = **in stock**.
- Product `871525` is confirmed from the product list (`productList/products_singles_6.json`): Lotad [Rain Splash | Aqua Wave] in the 89-card World Championship Deck 2005 expansion (with Medicham ex, Jirachi, Pidgeot, Nidoqueen, Milotic, Ludicolo); average sale €20; `low` is `null` today.
- The Cardmarket website returns 403 to scripts, so the file is the only clean route. Scraping is not used.
- Limits: the file only tells you in stock yes/no and the lowest price. It does not show how many copies are for sale, their condition or language, or the seller. Because the file is refreshed once a day, a listing can appear and sell before the 07:00 mail.

## Open questions (default used unless you say otherwise)

1. **Set release reminders:** default: show the set **every day** from 7 days before release, labelled "in 7 days" … "in 2 days", "**tomorrow**", and "**today**".

## Briefing rules

### Lotad alert (top of the mail)

- When `low` for product `871525` has a value: "🔔 Lotad (WCD05 DX 63) is available on Cardmarket from €X", with a link to the Cardmarket product page.
- When `low` is `null`, or the product is missing from the file: show nothing.
- When the file cannot be downloaded: show nothing at the top, and put "Cardmarket check unavailable" in the footer, so a failure is not mistaken for "not in stock".

### Calendar

- Merge today's events from the three calendars into one list, sorted by start time. Each line shows the title, the time range (for example "10:30–12:30"), and a short calendar label ("School", "School extra", "Private"). All-day events go at the top with "All day" as their time.
- Location is optional: add it to the line when the event has one, leave it out when it is empty. A missing location is never an error.
- When the same event (same start time and title) appears in two calendars, show it once.
- The commute uses the first timed event with a location **from the school timetable only**, minus `CYCLING_BUFFER_MINUTES`. Extra school and private events are shown in the list but get no train or departure advice.
- If the school timetable has no such event, skip the commute section and say "No commute needed today". The other events are still shown.

### Daylight (under the weather section, for the home location)

- Sunrise and sunset in 24-hour time (convert WeatherAPI's `"07:42 AM"` format).
- Day length, for example "8 h 31 min of daylight".

### News

- Two short lists: "🇧🇪 Belgium" (3 items) and "💻 Tech" (3 items). Each item: title, source (Google News) or points (Hacker News), and a link.
- Only items published in the last 24 hours. Strip the ` - <source>` suffix from Google News titles and show the source separately.
- Fewer than 3 items is fine. If a source fails, only that list shows "unavailable".
- Show titles and links only, no full article text.

### Pokémon sets

- **New set announced:** a set ID that was not in yesterday's saved snapshot → "New set announced: <name> (release <date>)".
- **Release reminder:** a set whose `releaseDate` is 0–7 days away → see open question 1.
- On the first run the snapshot does not exist yet. Then the client saves it and reports nothing, so the first briefing does not list every set ever made as "new".
- A set without a `releaseDate` is reported as new but gets no reminder.
- "Announced" means "new in TCGdex", not the official announcement date.
- Leave out the section when there is nothing to show.

## Implementation plan

1. [x] **Settings:** in `src/shared/settings.py`, keep `SCHEDULE_ICS_URL` and add the new variables (see "Settings needed"). Store all three calendar links as secret values so they never show up in `repr()` or logs. Add the new variable names, with empty values, to `.env.example`. *Done differently on request: the two Apple links were already in `.env.example`; the non-secret Cardmarket and TCGdex values are constants in their client files, and `.env.example` is unchanged.*
2. [x] **Models:** in `src/shared/models/`, add `CalendarEvent` (start, end, title, location optional, all-day flag, calendar label; it replaces `Lesson`), `Daylight`, `NewsItem` (title, source, link, published, points optional), `TcgSet`, `SetReleaseNotice`, and `CardAvailability` (product ID, name, in stock, lowest price optional, link). Add `daylight`, `belgian_news`, `tech_news`, `set_notices`, and `card_availability` to `DailyBriefing`.
3. [x] **`CalendarClient`:** rename `ScheduleClient` to `src/fetcher/clients/calendar_client.py`. One instance per feed, created with a link and a calendar label. It reads the feed, changes `webcal://` to `https://`, expands recurring events, and returns today's events in `Europe/Brussels` time, each tagged with its label. Never log the link; error messages use the label, not the URL.
4. [x] **Calendar merge (pure functions):** add `src/shared/advice/calendar_merger.py`. It combines the events of the three feeds, removes duplicates (same start and title), sorts them, and keeps track of which feeds failed. It also picks the commute event: the first timed event with a location from the school timetable only.
5. [x] **Daylight in `WeatherClient`:** read `forecast.forecastday[0].astro.sunrise` and `.sunset` and convert them to 24-hour `time` values.
6. [x] **`GoogleNewsClient`:** add `src/fetcher/clients/google_news_client.py`. It fetches the Belgium RSS feed, parses it with `feedparser`, and returns `NewsItem`s.
7. [x] **`HackerNewsClient`:** add `src/fetcher/clients/hacker_news_client.py`. It calls the Algolia search endpoint with the 24-hour filter and returns `NewsItem`s with points.
8. [x] **`TcgdexClient`:** add `src/fetcher/clients/tcgdex_client.py` with `list_sets()` (the GraphQL call). GraphQL `errors` in a 200 response count as a failure.
9. [x] **`CardmarketClient`:** add `src/fetcher/clients/cardmarket_client.py` with `get_price_guide_entry(product_id)`. It downloads the price guide file and returns the entry for that product, or `None`. Only the one entry is kept in memory and in the briefing, never the whole file.
10. [x] **Shared client rules (steps 6–9):** timeouts, retries, Pydantic validation, and a generic `User-Agent`, following the `python-api-client` skill.
11. [x] **Set snapshot store:** add a `SetSnapshotStore` interface in `src/shared/` and a local JSON file implementation (`output/state/tcg_sets.json`) that stores the set IDs seen. A Blob Storage implementation can replace it later without changing the logic.
12. [x] **Domain logic (pure functions):**
    - `src/shared/advice/set_release_tracker.py`: new sets and release reminders from snapshot + sets + today.
    - `src/shared/advice/news_selector.py`: last-24-hours filter, title clean-up, top 3.
    - `src/shared/advice/card_availability_checker.py`: price guide entry → `CardAvailability`.
    - `src/shared/advice/daylight_calculator.py`: day length.
13. [x] **Formatter and template:** in `HtmlEmailFormatter`:
    - Add the 🔔 Lotad line at the top.
    - Replace the schedule section with the calendar section.
    - Add daylight under the weather.
    - Add the news section and the "Pokémon sets" section.
    - Leave out a section when there is nothing to show.
14. [x] **Preview entry point:** connect the new clients in `src/preview_briefing.py`. If one source fails, only that section shows "unavailable".
15. [ ] **Tests:** mock all HTTP calls with small recorded sample payloads (a trimmed price guide, not the 16 MB file).
    - `test_calendar_client.py`: `webcal://`, all-day, recurring, and multi-day events, calendar label on each event, link not in error message.
    - `test_calendar_merger.py`: merge and sort across three feeds, duplicate removal, one or more feeds failing, events without a location, commute event pick (no location, only all-day events, no events, extra school or private event earlier than the first lesson is ignored).
    - `test_weather_client.py`: astro parsing, including `"12:05 AM"` / `"12:30 PM"`.
    - `test_google_news_client.py`: RSS parsing, source suffix, malformed feed.
    - `test_hacker_news_client.py`: hits with and without `url`, HTTP errors.
    - `test_tcgdex_client.py`: GraphQL sets, GraphQL `errors`, HTTP errors.
    - `test_cardmarket_client.py`: product found, product missing, HTTP errors.
    - `test_news_selector.py`: older than 24 hours, fewer than 3 items.
    - `test_set_release_tracker.py`: first run, new set, missing date, day boundaries 0/1/3/7/8, past sets.
    - `test_card_availability_checker.py`: `low` `null`, `low` set, entry missing.
    - `test_daylight_calculator.py` and `test_html_email_formatter.py`.
16. [ ] **Verify:** run `pytest`, then run the preview with real settings and check the HTML by eye.
17. [ ] **Update `AGENTS.md`:** replace "There is no application code yet" in "Current status" with a short summary of what exists, and update "Source and destination systems" with the sources that are now integrated (the three calendar feeds, WeatherAPI with daylight, iRail, Google News RSS, Hacker News, TCGdex, and the Cardmarket price guide). This gets its own commit approval.

## Definition of done

- [ ] All tests pass (`pytest`, no failures or errors).
- [ ] The project runs: `python -m src.preview_briefing` writes an HTML briefing to `output/` without crashing.
- [ ] Only school timetable events trigger the commute section; events without a location show without errors.
- [ ] The briefing shows one combined calendar list from all three feeds, plus the daylight, news, and Pokémon set sections, and the 🔔 Lotad line when the card is in stock.
- [ ] When one source fails, only that section shows "unavailable"; the Cardmarket failure appears in the footer.
- [ ] `SCHEDULE_ICS_URL`, `APPLE_SCHOOL_EXTRA_CALENDAR`, and `APPLE_CALENDAR_PRIVATE` never appear in logs, error messages, or the stored payload.
- [ ] `.env.example` lists the new variable names with empty values.
- [ ] `AGENTS.md` describes the current status and the integrated sources.
- [ ] Every new client has tests with mocked HTTP calls; no test downloads real data.

## Settings needed (the owner sets these; the agent never reads or writes `.env`)

| Variable                      | Example                                                                     | Secret              |
| ----------------------------- | --------------------------------------------------------------------------- | ------------------- |
| `SCHEDULE_ICS_URL`            | School timetable ICS link (already in use)                                  | Yes (private link)  |
| `APPLE_SCHOOL_EXTRA_CALENDAR` | iCloud public calendar link for extra school events (`webcal://` or `https://`) | Yes (private link) |
| `APPLE_CALENDAR_PRIVATE`      | iCloud public calendar link for private events (`webcal://` or `https://`)  | Yes (private link)  |
| `CARDMARKET_WATCH_PRODUCT_ID` | `871525`                                                                    | No                  |
| `CARDMARKET_WATCH_NAME`       | `Lotad (WCD05 DX 63)`                                                       | No                  |
| `CARDMARKET_WATCH_URL`        | `https://www.cardmarket.com/en/Pokemon/Products/Singles/WCD-2005/Lotad-WCD05DX-63` | No           |
| `TCGDEX_LANGUAGE`             | `en`                                                                        | No                  |

None of the new sources needs a key. New Python dependency: `feedparser`.

## Calendar link risks

Each of the three calendar links is a **read-only capability URL**: whoever has the link can read every event in that calendar (past and future), without logging in. Nobody can change or delete events through it.

- **Guessing it is not realistic.** The link contains a long random token.
- **Leaking it is the real risk**: through Git commits, logs, screenshots, error messages, shared chats, or stored payloads. Search engines only index it if it is posted on a public page.
- **Impact:** event titles, locations, and times show your daily routine and where you are. That is a privacy and safety risk more than a technical one. `APPLE_CALENDAR_PRIVATE` is the most sensitive of the three.
- **So treat it as a secret:** keep it in app settings or Key Vault, never log it or put it in the stored payload, and share only the calendars the briefing needs.
- **If an iCloud link leaks:** turn "Public Calendar" off and on again for that calendar in iCloud to get a new link (check once that the old one stops working), then update the setting. For the school timetable link, get a new link from the school system if it offers one.

## Constraints and guidance

- Follow the best practices and hard rules in `AGENTS.md`. There is no `ARCHITECTURE.md` yet.
- Use the `clean-code`, `python-api-client`, and `python-pytest` skills. Use Context7 only to check `httpx`, `feedparser`, `icalendar`, and `recurring-ical-events` signatures, and Fetch only for response schemas.
- No Azure triggers, Blob Storage, Service Bus, or sending logic in this plan.
- Never hardcode or log any of the three calendar links.
- Each added file or significant change gets its own commit approval, following the `committing` skill.
