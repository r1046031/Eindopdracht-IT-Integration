# Show a clear error message when the briefing e-mail fails

Issue: https://github.com/r1046031/Eindopdracht-IT-Integration/issues/15

## Constraints and guidance

- Follow the rules in `AGENTS.md`, including the scope limits (Python code only; no Azure resources, hosting configuration, or deployment).
- Follow the committing skill (`.agents/skills/committing/SKILL.md`) for every commit.
- Use the `clean-code` and `python-pytest` skills. No MCP lookup is needed: no new library is used.
- Tests use fakes and dummy secrets only; `.env` is never read by the agent.
- E-mail style: sentence case, no green backgrounds, readable in light and dark mode.

### Agreed with the user

- **Section message:** short reason plus attempts, for example "Weather for Brugge could not be loaded. Got this error: HTTP 503 after 3 attempts."
- **Placement:** in red inside the source's own section, which stays visible. The Cardmarket error stays in the footer. The yellow warning banner disappears; the card-in-stock banner stays.
- **Fallback e-mail:** a simple text card with the title, the date, "Today's briefing could not be made.", the error, a line that details are in the logs, and fixed links to NMBS, a weather site and Tweakers.
- **Fallback detail:** error type and step only, for example "Got this error: KeyError while gathering the data." The raw error text never goes in an e-mail.

### Design choices

- Messages are built from fixed safe wording, never from `str(error)`, which can hold response data.
- An answer in the wrong shape has no attempt count: "Got this error: the service sent an unexpected answer."
- An unexpected error (not a `BriefingError`) while gathering leads to the fallback e-mail, as the issue asks.
- What to wear and Commute stay visible when they cannot be worked out because the weather or school calendar failed, and say so.

## Implementation plan

1. [x] **Give errors a safe public reason** — in `src/shared/errors.py`, add a `public_reason` to `BriefingError` and its subclasses. In `tcgdex_client.py`, keep the GraphQL server's own text out of that reason. Add tests.
2. [x] **Turn all HTTP request failures into source failures** — in `src/shared/http_retry.py`, also convert non-retryable `httpx` errors (too many redirects, unreadable response, invalid URL) to `ExternalServiceError`, without retrying or naming the URL. Add tests.
3. [x] **Record failures per source** — add a source enum and a failure model in `src/shared/models/`. In `DailyBriefing`, replace `warnings` with these failures. `BriefingBuilder` records one for every source, including the cat, train disturbances and school weather, which now fail silently. Update the builder tests.
4. [x] **Show failures in their own section** — update the template and stylesheet with one shared error macro, and update the formatter tests. Goes in the same commit as step 3 if the tests cannot pass separately.
5. [x] **Add the fallback e-mail** — `FallbackEmailFormatter` in `src/sender/formatters/fallback_email_formatter.py`, built in plain Python with escaped text: no Jinja, stylesheet file or logo. Add tests.
6. [x] **Keep secrets out of the logs** — add a small redactor in `src/shared/` that removes the API key and calendar links, including their URL-encoded and `https://` forms, from a logged traceback. Add tests.
7. [x] **Use the fallback in the preview** — in `src/preview_briefing.py`, guard reading the settings, gathering the data and creating the e-mail (including loading the logo). On an error, log the redacted traceback and write the fallback HTML to `output/`. Add tests for a missing setting, a failing build and a failing render.
8. [ ] **Update `AGENTS.md`** — describe the failure messages and the fallback formatter under "Current status".
9. [ ] **Verify** — run `pytest` and `python -m src.preview_briefing`. Also render one briefing with every source failing and one fallback e-mail from fake data, and check both in light and dark mode.

## Definition of done

- [x] The look, wording and level of detail of the section message and the fallback e-mail are agreed with the user before implementation.
- [ ] Every failing source shows a clear, consistently worded error message in the e-mail, while the other sections still show normally.
- [ ] An unexpected error while building or rendering produces a readable fallback e-mail with the error instead of no output.
- [ ] The fallback e-mail still works when the normal template is broken.
- [ ] No error message in an e-mail contains an API key, calendar link or other secret.
- [ ] Failures are still logged with their technical details, without secrets.
- [ ] Tests cover a failing source, a failing build, a failing render and the absence of secrets in the messages.
- [ ] `python -m src.preview_briefing` runs and shows the change in `output/`.
- [ ] `pytest` passes.
- [ ] No secrets are hardcoded or logged, and no out-of-scope files were created or changed.
- [ ] Every change is committed after approval, per the committing skill.
- [ ] The plan file is removed, unless the user asked to keep it.
