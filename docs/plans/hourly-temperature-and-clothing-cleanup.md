# Hourly temperature table and clothing reason cleanup

## Goal

- Show the temperature per hour from 08:00 to 22:00 in the Weather section, for each forecast location (Brugge and Kortrijk).
- Remove the "Average daytime feels-like temperature" and "Coldest daytime feels-like temperature" lines under "What to wear".

## Feasibility

WeatherAPI's `forecast.json` already returns all 24 hours of the day, and `WeatherClient` already maps them to `WeatherForecast.hours` (`HourlyWeather.temperature_c`). No new API call, parameter, or setting is needed; the work is selection plus presentation.

## Constraints and guidance

- Follow the best practices and guidelines in `AGENTS.md` (there is no `ARCHITECTURE.md` yet) and the `clean-code` skill.
- Use the `python-pytest` skill for test changes. No MCP lookup is needed: the WeatherAPI response shape is already modelled and covered by `tests/fixtures/weatherapi_forecast.json`.
- New constants go in `src/shared/constants/weather.py`, not in `.env.example`.
- Keep domain logic in `src/shared/advice/` so the template only renders.
- A missing location (failed forecast) only drops its own column; no forecasts means no table.
- Commit gate per changed file, as `AGENTS.md` and the `committing` skill describe.

## Decisions

- **Window:** 08:00 up to and including 22:00 (15 rows), local time of the forecast.
- **Value shown:** actual temperature (`temp_c`), rounded to whole °C, matching the min–max line.
- **Layout:** one table, a row per hour and a column per location (`Hour | Brugge | Kortrijk`), placed under the weather lines and above rain/daylight.
- **Clothing reason:** the `reason` field exists only to carry these temperature lines, so remove `OutfitAdvice.reason` entirely. The "windy or cloudy, so add a layer" hint stays visible through the "Running sweater" item it adds.

## Implementation plan

1. [ ] **Add window constants** — `HOURLY_TEMPERATURE_START = time(8, 0)` and `HOURLY_TEMPERATURE_END = time(22, 0)` in `src/shared/constants/weather.py`.
2. [ ] **Add the model** — `HourlyTemperature` (`time: time`, `temperatures_c: dict[str, float]` keyed by location) in `src/shared/models/weather.py`.
3. [ ] **Add the selector** — `src/shared/advice/hourly_temperature_table.py` with `build_hourly_temperature_table(forecasts) -> list[HourlyTemperature]`, keeping only hours inside the window, ordered by time.
4. [ ] **Test the selector** — `tests/test_hourly_temperature_table.py`: window bounds (07:00 and 23:00 excluded, 08:00 and 22:00 included), two locations merged per hour, empty forecasts give an empty list.
5. [ ] **Wire into the briefing** — add `hourly_temperatures: list[HourlyTemperature]` to `DailyBriefing` and fill it in `BriefingBuilder.build`; update `tests/test_briefing_builder.py`.
6. [ ] **Render the table** — add the hourly table to the Weather block of `src/sender/templates/daily_briefing.html.j2` (inline styles, e-mail-safe `<table>`), showing "–" for a missing value.
7. [ ] **Remove the clothing reason** — drop `reason` from `OutfitAdvice` (`src/shared/models/advice.py`), from `clothing_advisor.py` (including the reason suffixes in `_advise_mild_running_outfit`), and the two reason `<p>` lines from the template.
8. [ ] **Update formatter and advisor tests** — `tests/test_html_email_formatter.py` (no `reason`, assert the hourly table renders and the feels-like lines are gone) and `tests/test_clothing_advisor.py` if it touches `reason`.
9. [ ] **Verify** — run `pytest`, then `python -m src.preview_briefing` and check the HTML in `output/`.

## Definition of done

- [ ] All tests pass.
- [ ] The project runs (`python -m src.preview_briefing` writes the briefing).
- [ ] The Weather section shows one row per hour from 08:00 to 22:00 with a temperature per location.
- [ ] "What to wear" shows no "Average…" or "Coldest… feels-like temperature" text, and `OutfitAdvice` has no `reason` field.
- [ ] Clothing advice items are unchanged for the same weather.
