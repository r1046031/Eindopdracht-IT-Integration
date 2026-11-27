# Briefing expansion: calendar, daylight, news, Pokémon sets, and Lotad alert

Add five things to the morning briefing:

1. The Apple Calendar replaces the school timetable feed.
2. A sunrise/sunset block goes under the weather.
3. A news section: top 3 Belgian news and top 3 tech news of the last 24 hours.
4. A Pokémon set section: new sets and sets releasing soon.
5. An availability alert for one hard-to-find card: Lotad (WCD05 DX 63).

## Agreed decisions

| Topic            | Decision                                                                                                                                                                                                 |
| ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Calendar         | Apple Calendar through **one** iCloud public calendar link (ICS) in `APPLE_CALENDAR_URL`. It replaces `SCHEDULE_ICS_URL`; the school timetable is already in the Apple Calendar. The link is treated as a secret (see "Calendar link risks") |
| Commute trigger  | The first **timed event of the day with a location** sets the commute time. All-day events and events without a location are ignored for the commute                                                      |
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

- Show all of today's events in one list, sorted by start time: time, title, and location. All-day events go at the top as "All day".
- The commute uses the first timed event with a location, minus `CYCLING_BUFFER_MINUTES`.
- If there is no such event, skip the commute section and say "No commute needed today". The other events are still shown.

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
- **Release reminder:** a set whose `releaseDate` is 0–7 days away → see open question 2.
- On the first run the snapshot does not exist yet. Then the client saves it and reports nothing, so the first briefing does not list every set ever made as "new".
- A set without a `releaseDate` is reported as new but gets no reminder.
- "Announced" means "new in TCGdex", not the official announcement date.
- Leave out the section when there is nothing to show.

## Implementation plan

1. [ ] **Settings:** in `src/shared/settings.py`, remove `SCHEDULE_ICS_URL` and add the new variables (see "Settings needed"). Store `APPLE_CALENDAR_URL` as a secret value so they never show up in `repr()` or logs.
2. [ ] **Models:** in `src/shared/models/`, add `CalendarEvent` (start, end, title, location, all-day flag; it replaces `Lesson`), `Daylight`, `NewsItem` (title, source, link, published, points optional), `TcgSet`, `SetReleaseNotice`, and `CardAvailability` (product ID, name, in stock, lowest price optional, link). Add `daylight`, `belgian_news`, `tech_news`, `set_notices`, and `card_availability` to `DailyBriefing`.
3. [ ] **`CalendarClient`:** rename `ScheduleClient` to `src/fetcher/clients/calendar_client.py`. It reads the `APPLE_CALENDAR_URL` feed, changes `webcal://` to `https://`, expands recurring events, and returns today's events in `Europe/Brussels` time. Add a pure function that picks the commute event (first timed event with a location). Never log the link; error messages say "Apple Calendar", not the URL.
4. [ ] **Daylight in `WeatherClient`:** read `forecast.forecastday[0].astro.sunrise` and `.sunset` and convert them to 24-hour `time` values.
5. [ ] **`GoogleNewsClient`:** add `src/fetcher/clients/google_news_client.py`. It fetches the Belgium RSS feed, parses it with `feedparser`, and returns `NewsItem`s.
6. [ ] **`HackerNewsClient`:** add `src/fetcher/clients/hacker_news_client.py`. It calls the Algolia search endpoint with the 24-hour filter and returns `NewsItem`s with points.
7. [ ] **`TcgdexClient`:** add `src/fetcher/clients/tcgdex_client.py` with `list_sets()` (the GraphQL call). GraphQL `errors` in a 200 response count as a failure.
8. [ ] **`CardmarketClient`:** add `src/fetcher/clients/cardmarket_client.py` with `get_price_guide_entry(product_id)`. It downloads the price guide file and returns the entry for that product, or `None`. Only the one entry is kept in memory and in the briefing, never the whole file.
9. [ ] **Shared client rules (steps 5–8):** timeouts, retries, Pydantic validation, and a generic `User-Agent`, following the `python-api-client` skill.
10. [ ] **Set snapshot store:** add a `SetSnapshotStore` interface in `src/shared/` and a local JSON file implementation (`output/state/tcg_sets.json`) that stores the set IDs seen. A Blob Storage implementation can replace it later without changing the logic.
11. [ ] **Domain logic (pure functions):**
    - `src/shared/advice/set_release_tracker.py`: new sets and release reminders from snapshot + sets + today.
    - `src/shared/advice/news_selector.py`: last-24-hours filter, title clean-up, top 3.
    - `src/shared/advice/card_availability_checker.py`: price guide entry → `CardAvailability`.
    - `src/shared/advice/daylight_calculator.py`: day length.
12. [ ] **Formatter and template:** in `HtmlEmailFormatter`:
    - Add the 🔔 Lotad line at the top.
    - Replace the schedule section with the calendar section.
    - Add daylight under the weather.
    - Add the news section and the "Pokémon sets" section.
    - Leave out a section when there is nothing to show.
13. [ ] **Preview entry point:** connect the new clients in `src/preview_briefing.py`. If one source fails, only that section shows "unavailable".
14. [ ] **Tests:** mock all HTTP calls with small recorded sample payloads (a trimmed price guide, not the 16 MB file).
    - `test_calendar_client.py`: `webcal://`, all-day, recurring, and multi-day events, commute event pick (no location, only all-day events, no events), link not in error message.
    - `test_weather_client.py`: astro parsing, including `"12:05 AM"` / `"12:30 PM"`.
    - `test_google_news_client.py`: RSS parsing, source suffix, malformed feed.
    - `test_hacker_news_client.py`: hits with and without `url`, HTTP errors.
    - `test_tcgdex_client.py`: GraphQL sets, GraphQL `errors`, HTTP errors.
    - `test_cardmarket_client.py`: product found, product missing, HTTP errors.
    - `test_news_selector.py`: older than 24 hours, fewer than 3 items.
    - `test_set_release_tracker.py`: first run, new set, missing date, day boundaries 0/1/3/7/8, past sets.
    - `test_card_availability_checker.py`: `low` `null`, `low` set, entry missing.
    - `test_daylight_calculator.py` and `test_html_email_formatter.py`.
15. [ ] **Verify:** run `pytest`, then run the preview with real settings and check the HTML by eye.

## Definition of done

- [ ] All tests pass (`pytest`, no failures or errors).
- [ ] The project runs: `python -m src.preview_briefing` writes an HTML briefing to `output/` without crashing.
- [ ] The briefing shows the calendar, daylight, news, and Pokémon set sections, and the 🔔 Lotad line when the card is in stock.
- [ ] When one source fails, only that section shows "unavailable"; the Cardmarket failure appears in the footer.
- [ ] `SCHEDULE_ICS_URL` is gone and `APPLE_CALENDAR_URL` never appears in logs, error messages, or the stored payload.
- [ ] Every new client has tests with mocked HTTP calls; no test downloads real data.

## Settings needed (the owner sets these; the agent never reads or writes `.env`)

| Variable                      | Example                                                                     | Secret              |
| ----------------------------- | --------------------------------------------------------------------------- | ------------------- |
| `APPLE_CALENDAR_URL`          | iCloud public calendar link (`webcal://` or `https://`)                     | Yes (private link)  |
| `CARDMARKET_WATCH_PRODUCT_ID` | `871525`                                                                    | No                  |
| `CARDMARKET_WATCH_NAME`       | `Lotad (WCD05 DX 63)`                                                       | No                  |
| `CARDMARKET_WATCH_URL`        | `https://www.cardmarket.com/en/Pokemon/Products/Singles/WCD-2005/Lotad-WCD05DX-63` | No           |
| `TCGDEX_LANGUAGE`             | `en`                                                                        | No                  |

`SCHEDULE_ICS_URL` is no longer used. None of the new sources needs a key. New Python dependency: `feedparser`.

## Calendar link risks

An iCloud public calendar link is a **read-only capability URL**: whoever has the link can read every event in that calendar (past and future), without logging in. Nobody can change or delete events through it.

- **Guessing it is not realistic.** The link contains a long random token.
- **Leaking it is the real risk**: through Git commits, logs, screenshots, error messages, shared chats, or stored payloads. Search engines only index it if it is posted on a public page.
- **Impact:** event titles, locations, and times show your daily routine and where you are. That is a privacy and safety risk more than a technical one.
- **So treat it as a secret:** keep it in app settings or Key Vault, never log it or put it in the stored payload, and share only the calendars the briefing needs.
- **If it leaks:** turn "Public Calendar" off and on again for that calendar in iCloud to get a new link (check once that the old one stops working), then update the setting.

## Constraints and guidance

- Follow the best practices and hard rules in `AGENTS.md`. There is no `ARCHITECTURE.md` yet.
- Use the `clean-code`, `python-api-client`, and `python-pytest` skills. Use Context7 only to check `httpx`, `feedparser`, `icalendar`, and `recurring-ical-events` signatures, and Fetch only for response schemas.
- No Azure triggers, Blob Storage, Service Bus, or sending logic in this plan.
- Never hardcode or log `APPLE_CALENDAR_URL`.
- Each added file or significant change gets its own commit approval, following the `committing` skill.
