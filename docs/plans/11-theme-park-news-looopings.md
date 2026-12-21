# Theme park news from Looopings

Issue: [#11](https://github.com/r1046031/Eindopdracht-IT-Integration/issues/11)

## Constraints and guidance

- Follow the rules in `AGENTS.md`, including the scope limits (Python code only; no Azure resources, hosting configuration, or deployment).
- Follow the committing skill (`.agents/skills/committing/SKILL.md`) for every commit.
- Use the `clean-code`, `python-api-client` and `python-pytest` skills.
- The feed URL `https://www.looopings.nl/rss/` (trailing slash required) is a public, non-secret constant at the top of the client module. No new setting is needed.
- Follow the `TweakersClient` / `GoogleNewsClient` pattern: feedparser, `send_with_retry`, skip incomplete entries, map to `NewsItem`.
- Before relying on it, check once how feedparser exposes `looopings:editorialTip` (expected key `looopings_editorialtip`) against the live feed.
- `theme_park_news` is `list[NewsItem] | None` with zero or one item, so it follows the "None means the source failed" rule and reuses the news template loop. ("No item in the last 24 hours" is an empty list.)
- The issue mentions Hacker News; the code uses Tweakers. Nothing changes there.

## Implementation plan

1. [x] **Model** — add `is_editorial_tip: bool = False` to `NewsItem`. (The `DailyBriefing` field moves to step 4, so every commit keeps the builder and tests working.)
2. [x] **Client** — add `src/fetcher/clients/looopings_client.py` with `LooopingsClient.fetch_headlines()` and `LooopingsClientSettings`; parse the editorial tip flag (`"1"` → `True`). Tests in `tests/test_looopings_client.py` with mocked HTTP: requested URL, mapping incl. flag, skipped incomplete items, unreadable feed, HTTP failure.
3. [x] **Selector** — add `select_theme_park_article(items, now)` to `src/shared/advice/news_selector.py`: newest editors' pick from the last 24 hours, otherwise the newest recent item, otherwise an empty list. Tests in `tests/test_news_selector.py`.
4. [x] **Builder** — add `theme_park_news: list[NewsItem] | None` to `DailyBriefing` (and the formatter test helper) and `theme_park_news: HeadlineSource` to `BriefingSources`; fill `theme_park_news` in `BriefingBuilder.build`, returning `None` and logging on `BriefingError`. Tests: article selected, failing feed only removes its own block.
5. [x] **Template** — add a "🎢 Theme parks" block to the news loop in `daily_briefing.html.j2` (title, link, source), and add Looopings to the footer's data list. Formatter tests for shown, unavailable and empty.
6. [x] **Preview wiring** — pass `LooopingsClient` in `src/preview_briefing.py`. (Done with step 4, since the new required source would otherwise break the preview.)
7. [x] **Docs** — name the Looopings source in `AGENTS.md` and `README.md`.
8. [ ] **Verify** — run `pytest` and `python -m src.preview_briefing`, and check the article in `output/`.

## Definition of done

- [ ] `LooopingsClient` fetches and parses `https://www.looopings.nl/rss/` into news items, including the editorial tip flag.
- [ ] The selector returns the newest editors' pick from the last 24 hours, falls back to the newest item, and returns nothing when there is no recent item.
- [ ] A failing Looopings feed does not break the rest of the briefing.
- [ ] The news section shows one theme park article with its title and link.
- [ ] Unit tests cover the client (mocked HTTP) and the selector.
- [ ] `pytest` passes.
- [ ] `python -m src.preview_briefing` runs and the output in `output/` shows the theme park article.
- [ ] No secrets are hardcoded or logged, and no out-of-scope files were created or changed.
- [ ] Every change is committed after approval, per the committing skill.
- [ ] The plan file is removed, unless the user asked to keep it.
