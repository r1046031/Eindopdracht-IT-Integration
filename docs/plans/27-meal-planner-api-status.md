# Show whether the My Meal Planner API is live

Issue: [#27](https://github.com/r1046031/Eindopdracht-IT-Integration/issues/27)

## Constraints and guidance

- Follow the rules in `AGENTS.md`, including the scope limits (Python code only; no Azure resources, hosting configuration, or deployment).
- Follow the committing skill (`.agents/skills/committing/SKILL.md`) for every commit.
- Use the `clean-code`, `python-api-client` and `python-pytest` skills. No MCP lookup is needed.
- Tests never contact the real API. No new environment variable or dependency is needed.

Agreed decisions:

- The section is called "API App taak", stands directly below News, is shown every day, and uses a Snorlax sprite.
- The plain text mail keeps its current text and gets a separate "API App taak" section. The other sections stay HTML only.
- Both versions show the status, the Belgian time of the check, and links to the app (`https://ilonadefevere.com`) and the API (`https://ilonadefevere.com/api`).
- Mail style: sentence case for new sentences, no green backgrounds, readable in light and dark mode.

How a result is chosen:

| Result | When |
|---|---|
| Live | HTTP 200 with status `UP` |
| Having problems | Any other status code (after the normal retries), another status, or an unreadable answer |
| Not reachable | A timeout or connection error on the last attempt |

## Implementation plan

1. [x] **Tell "no answer" apart from "bad answer"**: add `ServiceUnreachableError`, a subclass of `ExternalServiceError`, to `src/shared/errors.py`. `send_with_retry` raises it when the last attempt ends in a transport error. Other sources behave as before. Extend `test_http_retry.py`.
2. [x] **Add the model**: `src/shared/models/api_status.py` with the enum `ApiHealth` (live, having problems, not reachable) and `ApiStatus` (health and time of the check).
3. [x] **Add the client**: `src/fetcher/clients/meal_planner_client.py` with the health address as a constant. `MealPlannerClient.check_status()` turns every outcome into an `ApiStatus` and logs the technical reason. Test all three results, including a 503, a status `DOWN`, invalid JSON, and a timeout, in `test_meal_planner_client.py`.
4. [ ] **Add it to the briefing**: a `meal_planner_status` field in `DailyBriefing`, a source in `BriefingBuilder`, and the real client in `briefing_gatherer.py`. Update the shared test data. Test that an API that is down leaves the other sections and `failures` unchanged.
5. [ ] **Add the sprite**: `snorlax.png` from PokeAPI sprites, enlarged to 144 x 144 like the others, and its name in the README sprite table.
6. [ ] **Show it in the mail**: the two links in `src/shared/constants/meal_planner.py`, the section in the template and the plain text, and the API in the footer's data list. Update `test_html_email_formatter.py` for the section order, numbers, sprites, all three results, the time, and the links.
7. [ ] **Update the documentation**: list the new source in the README and `AGENTS.md`.
8. [ ] **Verify**: run `pytest` and `python -m src.preview_briefing`, and check the section in `output/`. The preview file only holds the HTML, so the tests check the plain text.

## Definition of done

- [ ] The briefing has a section that shows whether the My Meal Planner API is live, having problems, or not reachable.
- [ ] The section shows the Belgian time of the check.
- [ ] An API that is down or answers unexpectedly never stops the rest of the briefing, and the mail shows no technical error text.
- [ ] The section, with both links, appears in the HTML and the plain text version of the e-mail.
- [ ] The section is called "API App taak", stands directly below News, and shows Snorlax.
- [ ] Tests cover all three results without contacting the real API.
- [ ] The README and `AGENTS.md` list the new source.
- [ ] `pytest` passes.
- [ ] `python -m src.preview_briefing` runs and the output in `output/` shows the change.
- [ ] No secrets are hardcoded or logged, and no out-of-scope files were created or changed.
- [ ] Every change is committed after approval, per the committing skill.
- [ ] The plan file is removed, unless the user asked to keep it.
