# Brugge-only weather with Kortrijk difference notices

Issue: none

## Constraints and guidance

- Follow the rules in `AGENTS.md`, including the scope limits (Python code only; no Azure resources, hosting configuration, or deployment).
- Follow the committing skill (`.agents/skills/committing/SKILL.md`) for every commit.
- Use the `clean-code` and `python-pytest` skills. No MCP lookup is needed: the WeatherAPI fields used (`event`, `severity`, `daily_chance_of_snow`) are part of the forecast response that the client already requests.
- Agreed decisions:
  - Show only the Brugge forecast: one forecast column, one hourly strip, Brugge rain periods, Brugge daylight.
  - Clothing advice (outside and running) uses only Brugge.
  - Wind alerts show their colour code: severity Moderate → "Code yellow: wind", Severe → "Code orange: wind", Extreme → "Code red: wind"; an unknown severity shows "Wind warning". Other alerts keep their headline. Duplicate alerts are shown once.
  - Kortrijk is still fetched, but only to compare. A notice in English appears when Kortrijk's max temperature differs by ≥ 3 °C (warmer or colder), or its daily rain or snow chance is ≥ 20 percentage points higher than Brugge's, e.g. "In Kortrijk it will be 3° warmer (max 14°)." / "In Kortrijk the chance of rain is 25% higher (70%)."
  - If Kortrijk fails, only the comparison is left out (logged, no warning in the mail). If Brugge fails, the weather section shows the existing "unavailable" warning.

## Implementation plan

1. [x] **Weather data** — add `chance_of_snow_percent` to `WeatherForecast` and `event` to `WeatherAlert`; map `daily_chance_of_snow` and the alert `event` in `weather_client.py`; update the fixture, `conftest.py`, and `test_weather_client.py`.
2. [x] **Thresholds** — add `TEMPERATURE_DIFFERENCE_THRESHOLD_C = 3.0` and `PRECIPITATION_CHANCE_DIFFERENCE_THRESHOLD_PERCENT = 20` to `src/shared/constants/weather.py`.
3. [x] **Alert advice** — new `src/shared/advice/weather_alerts.py` (`describe_alerts`) with `tests/test_weather_alerts.py`.
4. [ ] **Comparison advice** — new `src/shared/advice/location_comparison.py` (`compare_with_home`) with `tests/test_location_comparison.py`.
5. [ ] **Single-location advice** — `build_hourly_strip(forecast)` returns one strip or `None`; `advise_clothing(home)` uses only the home forecast; update their tests.
6. [ ] **Briefing model and builder** — `DailyBriefing` gets `forecast`, `hourly_strip`, `weather_alerts`, and `school_weather_notices` instead of the lists; the builder fills them from Brugge and the Kortrijk comparison; update `test_briefing_builder.py`.
7. [ ] **Template** — show one forecast, the described alerts, the Kortrijk notices, one strip, and rain periods without a location prefix; update `test_html_email_formatter.py`.
8. [ ] **Verify** — run `pytest` and `python -m src.preview_briefing`, and check the output in `output/`.

## Definition of done

- [ ] The mail shows only Brugge's forecast, strip, rain periods, and daylight; nothing from Kortrijk's weather appears unless a difference notice applies.
- [ ] A wind alert shows its colour code ("Code yellow: wind") instead of the alert headline, and duplicates appear once.
- [ ] "In Kortrijk …" notices appear only for a ≥ 3 °C max-temperature difference or a ≥ 20-point higher rain or snow chance.
- [ ] Clothing advice uses only the Brugge forecast.
- [ ] `pytest` passes.
- [ ] `python -m src.preview_briefing` runs and the output in `output/` shows the change.
- [ ] No secrets are hardcoded or logged, and no out-of-scope files were created or changed.
- [ ] Every change is committed after approval, per the committing skill.
- [ ] The plan file is removed, unless the user asked to keep it.
