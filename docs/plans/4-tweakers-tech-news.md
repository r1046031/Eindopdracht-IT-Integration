# Replace Hacker News with the Tweakers tech news feed

Issue: https://github.com/r1046031/Eindopdracht-IT-Integration/issues/4

## Constraints and guidance

- Follow the rules in `AGENTS.md`, including the scope limits (Python code only; no Azure resources, hosting configuration, or deployment).
- Follow the committing skill (`.agents/skills/committing/SKILL.md`) for every commit.
- Use relevant skills (`clean-code`, `python-pytest`, `python-api-client`) as applicable. No MCP lookup is needed: the feed is plain RSS, parsed with `feedparser` like the Google News client.
- Chosen feed: Tweakers Nieuws RSS, `https://tweakers.net/feeds/nieuws.xml` (free, no key, Dutch, published by DPG Media). Checked: returns `200 application/rss+xml`, every item links to `tweakers.net/nieuws/...`.
- The feed URL is a non-secret constant at the top of the client module; no new environment variable is needed.
- Tweakers has no points, so `NewsItem.points` and the points ranking are removed; the selector keeps feed order (newest first).

## Implementation plan

1. [x] **Add `TweakersClient`** — `src/fetcher/clients/tweakers_client.py` with `fetch_headlines()`, using `send_with_retry`, `feedparser`, and skipping incomplete items. As a safeguard it keeps only items whose link host is `tweakers.net`, so no item can link to x.com or another site. Tests in `tests/test_tweakers_client.py` with the HTTP call mocked: mapping, incomplete items skipped, foreign links dropped, unreadable feed raises `PayloadValidationError`, HTTP 503 raises `ExternalServiceError`.
2. [x] **Use it in the briefing** — `briefing_builder.py`: `tech_news` becomes a `HeadlineSource`, `_fetch_tech_news` calls `fetch_headlines()`; remove the unused `StorySource` protocol. `preview_briefing.py` builds a `TweakersClient`. Update `tests/test_briefing_builder.py`, including the failing-source case (section is `None`, rest of the briefing still built).
3. [x] **Remove Hacker News** — delete `src/fetcher/clients/hacker_news_client.py` and `tests/test_hacker_news_client.py`.
4. [x] **Drop points** — remove `NewsItem.points`, the points sort in `news_selector.py`, and the points branch of the `story_source` macro in `daily_briefing.html.j2`; update `test_news_selector.py`, `test_html_email_formatter.py`, `test_google_news_client.py`, `test_briefing_builder.py`.
5. [x] **Credit the new source** — template footer names Tweakers instead of Hacker News; `AGENTS.md` and `README.md` list "Tweakers Nieuws RSS feed" as the tech news source.
6. [ ] **Verify** — run `pytest` and `python -m src.preview_briefing`; check the tech section in `output/` shows Tweakers items with `tweakers.net` links.

## Definition of done

- [ ] The tech news section no longer uses Hacker News and only shows items from the Tweakers Nieuws feed.
- [ ] No tech news item links to social media posts such as x.com (only `tweakers.net` links are kept).
- [ ] `TweakersClient` has unit tests with the external API mocked, including a failing-source case.
- [ ] `AGENTS.md` and the README name the new tech news source.
- [ ] `pytest` passes.
- [ ] `python -m src.preview_briefing` runs and the output in `output/` shows the change.
- [ ] No secrets are hardcoded or logged, and no out-of-scope files were created or changed.
- [ ] Every change is committed after approval, per the committing skill.
- [ ] The plan file is removed, unless the user asked to keep it.
