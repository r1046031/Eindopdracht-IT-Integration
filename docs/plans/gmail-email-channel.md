# Send the daily briefing through Gmail

Issue: [#19](https://github.com/r1046031/Eindopdracht-IT-Integration/issues/19)

## Constraints and guidance

- Follow the rules in `AGENTS.md`, including the scope limits (Python code only; no Azure resources, hosting configuration, or deployment). Never open `.env`.
- Follow the committing skill (`.agents/skills/committing/SKILL.md`) for every commit.
- Use the `clean-code` and `python-pytest` skills. No MCP lookup is expected: sending uses only `smtplib` and `email` from the standard library, so there is no new dependency.
- Out of scope: `BRIEFING_RECIPIENTS` (#5) and the Azure triggers (#21).
- The preview must keep working without Gmail credentials, so these get their own `EmailSettings` class instead of new fields on `Settings`.
- SMTP exceptions can quote addresses. The channel logs only the error type and SMTP status code, and raises with `from None` so the original never reaches a traceback.
- Gmail ignores `prefers-color-scheme`, so the mail may not use our dark theme there. The stylesheet (9.8 KB) is below Gmail's 16 KB limit.
- Tests use a fake SMTP connection and never contact Gmail.

### Owner steps (needed before step 9)

- Create the Gmail account, turn on 2-Step Verification, and create an app password.
- Set `GMAIL_ADDRESS` and `GMAIL_APP_PASSWORD` in the local `.env`.
- Add both to the Key Vault and to the sender Function App's settings (`infra/` currently gives the sender no secret settings).

## Implementation plan

1. [x] **Add the e-mail settings** — `EmailSettings` in `src/shared/settings.py` with `from_environment()` and `list_secrets()`, both fields hidden from `repr()`; add the empty placeholders to `.env.example`; test missing values, `repr()`, and the secrets list.
2. [x] **Add the e-mail model** — `src/shared/models/email.py` with `EmailContent` (subject, HTML, plain text, inline images) and `InlineImage` (content ID, media type, bytes).
3. [x] **Return `EmailContent` from both formatters** — `HtmlEmailFormatter` points the logo to `cid:` and includes the image; `FallbackEmailFormatter` has no images. Both add a subject and a short plain-text alternative. In the same step, the preview replaces each `cid:` with a `data:` URI, so its file still works on its own. Update the tests.
4. [x] **Share the briefing creation** — move `make_email` and its helpers from `src/preview_briefing.py` to `src/briefing_email.py`, so the preview and the send command use the same code, including the fallback. Log redaction must also cover the Gmail credentials, even when reading the other settings fails.
5. [x] **Share the retry wait** — make the backoff function in `src/shared/http_retry.py` public, so the channel uses the same `RetryPolicy` and delays.
6. [x] **Add `EmailChannel`** — `src/sender/channels/email_channel.py` sends `EmailContent` to the given recipients through `smtp.gmail.com:587` with verified STARTTLS and a timeout. It retries connection errors, timeouts, and temporary (4xx) SMTP answers; a rejected login and other permanent (5xx) answers fail at once. Failures raise `ExternalServiceError`. One `Message-ID` is kept across attempts, so a retry is recognisable as the same mail. Test the message structure, STARTTLS before login, retries, a rejected login, and that no address or password reaches the logs or errors.
7. [x] **Add the send command** — `python -m src.send_briefing [--date YYYY-MM-DD]` reads the e-mail settings first, makes the briefing or the fallback, and sends it to `GMAIL_ADDRESS`. A failure is logged and gives a non-zero exit code. Test success, fallback, and missing settings.
8. [x] **Update the documentation** — describe the channel, command, and variables in `README.md` and `AGENTS.md`.
9. [x] **Verify** — run `pytest` and the preview, then, after the owner's go-ahead, send one real mail; the owner checks the layout and logo in Gmail (web and phone). Gmail converts WebP to JPG, so if the transparent logo looks wrong, propose a PNG version.

## Definition of done

- [x] Owner: the new Gmail account exists, with 2-Step Verification and an app password.
- [ ] Owner: `GMAIL_ADDRESS` and `GMAIL_APP_PASSWORD` are set in the local `.env`, the Key Vault, and the Function App settings.
- [x] `EmailChannel` sends the HTML briefing with a plain-text alternative through Gmail SMTP over STARTTLS.
- [x] A missing credential fails with a `MissingSettingError` that names the variable.
- [x] The credentials and recipients never show up in logs, error messages, or `repr()`.
- [x] Temporary connection errors are retried, and a rejected login fails right away with a clear error.
- [x] When the briefing cannot be made, the fallback e-mail is sent instead.
- [x] A real test mail arrives in Gmail with the Lotad logo visible, and the preview still shows the logo.
- [x] `.env.example` has empty `GMAIL_ADDRESS=` and `GMAIL_APP_PASSWORD=` placeholders.
- [x] Tests cover sending, retries, a rejected login, and missing settings, without contacting Gmail.
- [x] `python -m src.preview_briefing` runs and shows the briefing in `output/`.
- [x] `pytest` passes.
- [x] No secrets are hardcoded or logged, and no out-of-scope files were created or changed.
- [ ] Every change is committed after approval, per the committing skill.
- [ ] The plan file is removed, unless the user asked to keep it.
