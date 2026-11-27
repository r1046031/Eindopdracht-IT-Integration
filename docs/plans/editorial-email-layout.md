# Editorial e-mail layout with light and dark mode

Restyle the daily briefing e-mail after the two references: the airy, asymmetric travel newsletter (big uppercase headlines, thin rules, black buttons) and the "Eloise" newsletter (letter-spaced serif masthead, rule above and below each kicker, outlined button, near-black dark theme). The hourly table becomes an Apple Weather style strip that scrolls left to right. All CSS moves to its own file.

## Design direction

- **Masthead**: `THE MORNING BRIEF` in a letter-spaced serif (Georgia), centred, with the date under it as a kicker: `FRIDAY | 27.11.26`.
- **Section kickers**: every section opens with a full-width hairline rule, then a small uppercase label with a number, Eloise style: `01 | WEATHER`, `02 | WHAT TO WEAR`, `03 | TODAY`, `04 | COMMUTE`, `05 | NEWS`, `06 | POKÉMON SETS`. A Jinja `namespace` counter numbers them, so a left-out section leaves no gap.
- **Headlines**: a large, bold, uppercase sans-serif headline per section that says the essence, travel-newsletter style. Examples: `9° AND SHOWERS`, `TAKE THE 07:24`, `NOTHING PLANNED`. The body text under it stays in a readable serif.
- **Weather hero**: two columns on desktop (big temperature range left, condition, rain and daylight right), stacked on mobile.
- **Hourly strip** (replaces the table): a rounded card per location, Apple Weather style. A muted label row (`Brugge · Temperature (°C)`), then one column per hour: hour on top (`Now` for the current hour, otherwise `09`), a weather emoji, the temperature (`9°`). The row scrolls horizontally with `overflow-x: auto`. Soft blue gradient card in light mode, deep navy in dark mode.
- **Buttons**: rounded corners (pill, `border-radius: 999px`). Solid ink button for the main action (Cardmarket alert: `VIEW OFFER`), outlined button for secondary actions (lead news story: `READ MORE`). Buttons are table-based so Outlook still shows a clickable block.
- **News**: the first item per list is a "lead story" with its own headline and a `READ MORE` button; the rest is a compact list.
- **Calendar**: each event gets a small rounded chip for its calendar (`School`, `School extra`, `Private`), each with its own colour.
- **Commute**: the train to take is a "ticket" card with departure → arrival in large digits; backups are plain rows under it.
- **Alerts**: card alert and source warnings become full-width banners with a coloured left edge, readable in both themes.
- **Footer**: rule, then the data sources in small caps.

## Light and dark mode

- `<meta name="color-scheme" content="light dark">` and `<meta name="supported-color-schemes" content="light dark">` in the head.
- Colours are defined once per theme in the CSS file: light = warm paper `#faf8f5` / ink `#111111`; dark = `#111111` / `#f2f2f2`, like the Eloise reference. Dark values sit in `@media (prefers-color-scheme: dark)`.
- Known limit: Apple Mail, iOS Mail and Outlook for Mac follow the media query. Gmail does not; it inverts colours itself. The design avoids pure-white backgrounds behind dark text in key places, so Gmail's inversion still looks deliberate.

## Separate CSS file

- New file `src/sender/templates/daily_briefing.css` holds every style; the template has no `style="..."` attributes left.
- The template head contains only `<style>{% include "daily_briefing.css" %}</style>`. A `<link rel="stylesheet">` is not used, because e-mail clients do not load external stylesheets; the include inlines the file into the style tag at render time.
- Known limit: a few clients (Gmail app with non-Google accounts, old Outlook) strip `<style>`. The e-mail then falls back to plain, readable HTML. Inlining CSS with a tool such as `premailer` would fix that, but contradicts "only a style tag", so it is left out unless you want it.

## Constraints and guidance

- Follow the best practices and guidelines in `AGENTS.md` (clean code, naming, commit gate per file). There is no `ARCHITECTURE.md` in the repository.
- Skills: `clean-code` for all code, `python-pytest` for test updates. No MCP lookup is expected; Context7 only if a Jinja `include` detail needs checking.
- Only Python, the Jinja template, and its CSS change. No Azure, hosting, or CI files.
- The hourly strip needs a weather icon per hour, so the WeatherAPI client also reads the condition `code` and `is_day`; the emoji mapping is pure domain logic in `src/shared/advice/`.
- Mobile first: the container is max 600 px wide and every two-column block stacks below 600 px.

## Implementation plan

1. [x] **Read condition code and day/night** — add `code` to `_Condition` and `is_day` to `_Hour` in `weather_client.py`; add `condition_code: int` and `is_day: bool` to `HourlyWeather`. Update `test_weather_client.py` and its fixture.
2. [ ] **Weather emoji mapping** — new `src/shared/advice/weather_icon.py` with `weather_emoji(condition_code, is_day) -> str` (☀️/🌙 clear, ⛅ partly cloudy, ☁️ cloudy, 🌫 fog, 🌦/🌧 rain, ⛈ thunder, 🌨/❄️ snow; a neutral fallback for unknown codes). Tests in `tests/test_weather_icon.py`.
3. [ ] **Hourly strip model** — replace `HourlyTemperature` (one row per hour, all locations) with `HourlyStrip(location, slots: list[HourSlot])` where `HourSlot` has `time`, `temperature_c` and `emoji`. Rename `hourly_temperature_table.py` to `hourly_strip.py` (`build_hourly_strips`), keep the 08:00–22:00 window, and rename `DailyBriefing.hourly_temperatures` to `hourly_strips`. Update `briefing_builder.py` and the tests.
4. [ ] **CSS file** — create `src/sender/templates/daily_briefing.css` with theme colours, typography, rules, kickers, buttons, chips, banners, ticket card, hourly strip, and the dark-mode and mobile media queries.
5. [ ] **Rewrite the template** — rebuild `daily_briefing.html.j2` with the editorial layout above, class names only, the `<style>{% include %}</style>` head, the colour-scheme metas, the section counter, and the hourly strip (with `Now` for the current hour when the briefing day is today). Add a formatter filter only if a format cannot be expressed cleanly in Jinja (for example `short_date` for `27.11.26`).
6. [ ] **Update formatter tests** — adjust `test_html_email_formatter.py` to the new markup, and add tests: the CSS is inside the `<style>` tag, no `style="` attributes remain, the strip shows hour, emoji, and temperature per location, buttons link to the right URL, and the dark-mode media query is present.
7. [ ] **Verify** — run `pytest`; run `python -m src.preview_briefing` and open the file in `output/` in a browser at 600 px and 375 px wide, in light mode and with dark mode emulated (DevTools → Rendering → `prefers-color-scheme: dark`). Check that the strip scrolls sideways.

## Definition of done

- [ ] All tests pass.
- [ ] The project runs: `python -m src.preview_briefing` writes the new e-mail to `output/`.
- [ ] The template contains no inline `style` attributes; all styling lives in `daily_briefing.css`, pulled in by one `<style>` tag.
- [ ] Every section is separated by a rule and opens with a numbered kicker.
- [ ] The hourly temperatures show as a horizontally scrolling strip with hour, emoji, and temperature per location; the old table is gone.
- [ ] All buttons have rounded corners.
- [ ] The preview looks right in both light and emulated dark mode, on desktop and mobile width.
