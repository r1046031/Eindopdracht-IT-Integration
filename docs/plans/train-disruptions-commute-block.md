# Train disruptions in the commute block

Issue: [#6 Show train disruptions on the Brugge–Kortrijk line in the commute block](https://github.com/r1046031/Eindopdracht-IT-Integration/issues/6)

## Constraints and guidance

- Follow the rules in `AGENTS.md`, including the scope limits (Python code only; no Azure resources, hosting configuration, or deployment).
- Follow the committing skill (`.agents/skills/committing/SKILL.md`) for every commit: one step per commit, together with this plan file.
- Use the `clean-code`, `python-api-client` and `python-pytest` skills. No MCP lookup is needed: the feed format was checked against the live endpoint.
- The feed is `GET https://api.irail.be/disturbances/?format=json&lang=en` (no key; the server answers with a redirect, so the request must follow redirects). Each entry has `title`, `description`, `type` (`disturbance` or `planned`), `timestamp` (Unix seconds, as a string) and `link`.
- The English feed may use other names for the stations (for example `Bruges`, `Courtrai`). The station names and their aliases are non-secret constants in `src/shared/constants/commute.py`.
- Disruptions are fetched only when a commute is needed. A failing feed is logged as a warning and gives an empty list; the train plan and the rest of the briefing stay.
- No new settings or environment variables are needed.

## Implementation plan

1. [x] **Model** — add a frozen `TrainDisturbance` model (`title`, `description`, `kind` as an enum `disturbance`/`planned work`, `published_at`, `link`) and a `disturbances: list[TrainDisturbance] = []` field on `CommutePlan` in `src/shared/models/commute.py`.
2. [x] **Constants** — add `COMMUTE_STATION_NAMES` (Brugge, Bruges, Kortrijk, Courtrai) to `src/shared/constants/commute.py`.
3. [x] **Client** — add `NmbsClient.fetch_disturbances()` in `src/fetcher/clients/nmbs_client.py`: uses `send_with_retry`, follows the redirect, validates with private Pydantic models and raises `PayloadValidationError` on a bad payload. Add a trimmed fixture `tests/fixtures/irail_disturbances.json` and tests in `tests/test_nmbs_client.py` (query parameters, mapping, invalid payload, retry on server error).
4. [ ] **Filter** — add `src/shared/advice/disturbance_filter.py` with `select_commute_disturbances(disturbances, station_names)`: keeps entries whose title or description mentions a station name as a whole word, case-insensitive. Tests in `tests/test_disturbance_filter.py` (matching title, matching description, alias, unrelated entry, no false match inside another word).
5. [ ] **Builder** — in `src/fetcher/briefing_builder.py`, fetch and filter the disruptions in `_plan_commute` and pass them to the plan; on `BriefingError` log a warning and use an empty list. Extend the trains source protocol and the fakes in `tests/test_briefing_builder.py`; test the success path and the feed-failure path (commute plan still present, no disruptions).
6. [ ] **Template** — in `src/sender/templates/daily_briefing.html.j2`, add a short "Disruptions" list in the commute block (title linking to the details), shown only when `briefing.commute.disturbances` is not empty. Test both cases in `tests/test_html_email_formatter.py`.
7. [ ] **Docs** — mention the disturbances feed under Commute in `AGENTS.md` and `README.md`.
8. [ ] **Verify** — run `pytest` and `python -m src.preview_briefing` on a school day, and check the commute block in `output/`.

## Definition of done

- [ ] The NMBS client fetches and validates the iRail disturbances feed, with retries and a timeout.
- [ ] Only disruptions that mention a Brugge–Kortrijk commute station are kept; unrelated disruptions are left out.
- [ ] The commute block lists the relevant disruptions with title and link, and shows nothing extra when there are none or when no commute is needed.
- [ ] A failing disturbances feed only drops the disruptions part, not the commute block or the briefing.
- [ ] Unit tests cover the client parsing, the station filter, and the feed-failure path.
- [ ] `pytest` passes.
- [ ] `python -m src.preview_briefing` runs and the output in `output/` shows the change.
- [ ] No secrets are hardcoded or logged, and no out-of-scope files were created or changed.
- [ ] Every change is committed after approval, per the committing skill.
- [ ] The plan file is removed, unless the user asked to keep it.
