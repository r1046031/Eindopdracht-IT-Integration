# Fix the briefing that was not sent on 29 December 2026

Issue: https://github.com/r1046031/Eindopdracht-IT-Integration/issues/39

## Constraints and guidance

- Follow the rules in `AGENTS.md`. For this issue the owner asked the agent to also do the work in Azure and `infra/`. The owner does everything that needs a secret value.
- Follow the committing skill (`.agents/skills/committing/SKILL.md`) for every commit.
- Use the `clean-code`, `python-pytest` and `azure-functions-python` skills if code has to change. No MCP lookup is needed.
- Never put secrets, connection strings or e-mail addresses in the issue, the logs or this plan.

## Cause

The sender Function App has no `BRIEFING_RECIPIENTS` setting. The change to `infra/locals.tf` of 28 December was never applied in Azure, and `infra/secrets.tf` did not create the Key Vault secret it refers to.

On 29 December the fetcher put its message on the queue at 06:45. At 07:00 the sender failed 10 times with `MissingSettingError`, before it made any mail. The message then went to the dead-letter queue.

## Implementation plan

1. [x] **Find the cause** — from the logs, the queue and the names of the sender's settings.
2. [x] **Add the secret to `infra/secrets.tf`** — a `briefing_recipients` variable and a `BRIEFING-RECIPIENTS` secret. A dry run adds the secret and the setting, and deletes nothing.
3. [x] **Apply it (owner)** — run `tofu apply`, because it asks for the addresses.
4. [x] **Check the setting** — the Key Vault reference of `BRIEFING_RECIPIENTS` is resolved; restart the sender if it is not.
5. [ ] **Write the cause on the issue** — draft a comment without secrets or addresses, and post it after approval.
6. [ ] **Verify** — `pytest` passes, and the logs show that the next 07:00 mail was sent. The owner checks that it arrived at every recipient.

## Definition of done

- [ ] The cause is found in the logs of the fetcher and sender Function Apps and the state of the queue, and is written in a comment on the issue, without secrets or e-mail addresses.
- [x] The cause is fixed; if it is in the code, a test covers it.
- [ ] A scheduled run in Azure delivers the 07:00 briefing to the Lotad's News Letter account and to every address in `BRIEFING_RECIPIENTS`.
- [x] `pytest` passes.
- [ ] If the code changed the briefing: `python -m src.preview_briefing` runs and the output in `output/` shows the change.
- [ ] No secrets are hardcoded or logged, and only files that the owner approved were created or changed.
- [ ] Every change is committed after approval, per the committing skill.
- [ ] The plan file is removed, unless the user asked to keep it.
