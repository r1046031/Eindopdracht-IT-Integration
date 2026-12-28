# Send the briefing to a configurable list of recipients

Issue: https://github.com/r1046031/Eindopdracht-IT-Integration/issues/5

## Constraints and guidance

- Follow the rules in `AGENTS.md`, including the scope limits (Python code only; no Azure resources, hosting configuration, or deployment).
- Follow the committing skill (`.agents/skills/committing/SKILL.md`) for every commit.
- Use the `clean-code` and `python-pytest` skills. No MCP lookup and no new dependency is needed.
- **Environment variable, not a `recipients.txt`.** The addresses are private data. A committed file would publish them in Git, and an ignored file would never reach Azure, because GitHub Actions deploys only what is in the repository. `BRIEFING_RECIPIENTS=first@example.com,second@example.com` works the same locally and in Azure, and changing it needs no deploy.
- **In `EmailSettings`, not `Settings`.** The issue was written before the settings were split. Only sending needs the recipients, so the preview keeps working without them.
- `EmailChannel` already sends to several recipients, and hides them from each other. It does not change.
- The Gmail account no longer gets the mail by itself; it must be on the list to receive it.

## Implementation plan

1. [x] **Read the recipients in `src/shared/settings.py`**
   - Add `BRIEFING_RECIPIENTS_VARIABLE` and `EmailSettings.recipients`, a list that is left out of `repr()`.
   - Split on commas, trim whitespace, skip empty entries, and remove duplicates (ignoring upper and lower case) while keeping the order.
   - Raise `MissingSettingError` when no address is left (also for `" , "`), and `InvalidSettingError` when one is malformed. Neither shows the value. The check is simple: one `@`, a dot in the domain, and no spaces or separators such as `;`.
   - Add the recipients to `EmailSettings.list_secrets()`, so the logs redact them.
   - Test one address, several addresses, whitespace, duplicates, missing, empty and malformed values, `repr()` and the secrets list. Add the setting to the existing test environments.
2. [ ] **Send to the recipients** — use `settings.recipients` in `src/sender/briefing_sender.py` and `src/send_briefing.py` instead of the Gmail address. Update their tests to expect every recipient, and test that a missing setting stops the command before it makes a briefing.
3. [ ] **Update `.env.example`** — add an empty `BRIEFING_RECIPIENTS=` with a comment about the commas.
4. [ ] **Update `README.md`** — add the setting to the configuration table, name it as a setting the sender needs in Azure, and correct the text that says the mail goes to the Gmail account itself.
5. [ ] **Update `AGENTS.md`** — correct the `send_briefing`, settings and destination descriptions.
6. [ ] **Verify** — run `pytest`, and search the code and documentation for texts that still call the Gmail account the only recipient.
7. [ ] **Owner: set `BRIEFING_RECIPIENTS`**
   - Locally in `.env`, then run `python -m src.send_briefing` and check that both addresses get the mail.
   - In Azure on the sender app **before merging**: a merge deploys at once, and without the setting the sender cannot send. The Gmail settings go through Key Vault in `infra/locals.tf` and `infra/secrets.tf`, so this one can follow the same pattern.

## Definition of done

- [ ] `BRIEFING_RECIPIENTS` takes one or more comma-separated e-mail addresses, and `EmailSettings` returns them as a list.
- [ ] A missing, empty or malformed value fails with a clear error that names the variable, not its value.
- [ ] Recipient addresses never show up in logs or in `repr(EmailSettings)`.
- [ ] The e-mail sender sends the briefing to every configured recipient.
- [ ] `.env.example` has an empty `BRIEFING_RECIPIENTS=` placeholder.
- [ ] Tests cover parsing one address, several addresses, whitespace, duplicates, and invalid input.
- [ ] `pytest` passes.
- [ ] No secrets are hardcoded or logged, and no out-of-scope files were created or changed.
- [ ] Every change is committed after approval, per the committing skill.
- [ ] The plan file is removed, unless the user asked to keep it.
