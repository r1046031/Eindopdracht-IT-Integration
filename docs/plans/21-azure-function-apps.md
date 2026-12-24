# Run the fetcher and sender in the Azure Function Apps

Issue: https://github.com/r1046031/Eindopdracht-IT-Integration/issues/21

## Constraints and guidance

- Follow the rules in `AGENTS.md`, including the scope limits (Python code only; no Azure resources, hosting configuration, or deployment). Steps marked **Owner** are done by hand by the owner.
- Follow the committing skill (`.agents/skills/committing/SKILL.md`) for every commit.
- Use the `azure-functions-python`, `clean-code` and `python-pytest` skills, and Context7 to check the Azure SDK signatures.
- Triggers stay thin; the work happens in services that tests can call with fakes. No test contacts Azure or Gmail.
- The fetcher and sender share only `src/shared`, Blob Storage and the queue message.

### Design choices

- **One code package, two apps.** Azure looks for `function_app.py` in the project root, and both apps get the same code. A new, non-secret setting `FUNCTION_APP_ROLE` (`fetcher` or `sender`) decides which trigger the root file registers, so the timer never runs in the sender.
- **Timer.** Flex Consumption timers run in UTC. The timer fires at 04:45 and 05:45 UTC (`0 45 4,5 * * *`), and the code only continues when it is the 06:00 hour in Brussels. That is 06:45 local time in both summer and winter. The queue then holds the message back until 07:00 Belgian time (a scheduled Service Bus message), so the sender mails the briefing at 07:00 and not earlier.
- **Blob keys.** `briefings/<day>/<time>.json` for the payload, `emails/<day>/<time>.html` for the result, and `state/tcg_sets.json` for the seen sets.
- **Queue message.** It holds the day, the run time, and either the payload key or the failed step with its public reason. Nothing else.
- **Gmail.** #19 is finished, so the sender mails the briefing to the Gmail account itself (a recipient list is #5) and then saves the HTML. If that HTML already exists, a redelivered message is skipped, so the mail is not sent twice.

## Implementation plan

1. [x] **Add the Azure packages** — `azure-functions`, `azure-storage-blob` and `azure-servicebus` in `requirements.txt`; install them in the virtual environment.
2. [x] **Read the Azure settings** — `AzureSettings` in `src/shared/settings.py` for the four existing variables, with the connection strings (and the keys inside them) kept out of `repr()` and redacted; quiet the Azure SDK request logs in `log_setup.py`. Extend the settings and log tests.
3. [x] **Store payloads in Blob Storage** — `src/shared/payload_store.py` saves and loads a `DailyBriefing` and saves the rendered HTML; storage errors become a `BriefingError`. Test with a fake container, including a full JSON round trip.
4. [x] **Keep the seen sets in Blob Storage** — a blob version of `SetSnapshotStore`; the preview keeps the JSON file.
5. [x] **Define the queue message** — a `BriefingMessage` model in `src/shared/models/`, and a small publisher in `src/fetcher/`. Test that the message holds no calendar data or secrets.
6. [x] **Let the fallback e-mail work from a message** — move `BriefingStep` to `src/shared`, and let `FallbackEmailFormatter` take a public reason instead of an exception.
7. [x] **Split `src/briefing_email.py`** — move gathering the data into `src/fetcher/`, with the snapshot store passed in, so the fetcher and the local commands share it.
8. [x] **Build the fetcher** — a service that builds, saves and publishes, and publishes the failure when a step fails; plus its timer trigger with the 06:00-hour check. Test summer, winter and failures.
9. [x] **Build the sender** — a service that loads, renders, mails and saves, or renders the fallback e-mail; plus its Service Bus trigger. A failure is logged with redaction and raised again without secrets. Test success, fallback, redelivery and failure.
10. [x] **Add the root `function_app.py`** — registers the trigger that matches `FUNCTION_APP_ROLE`. Test both roles and a missing setting.
11. [ ] **Update the documentation** — the Azure flow and new settings in `README.md`, the status in `AGENTS.md`, and the outdated README line that says there is no infrastructure-as-code.
12. [ ] **Verify locally** — run `pytest` and `python -m src.preview_briefing`.
13. [ ] **Owner: prepare Azure** — add `host.json` with the Service Bus extension bundle; add `FUNCTION_APP_ROLE` to both apps and `GMAIL_ADDRESS` and `GMAIL_APP_PASSWORD` (through the Key Vault) to the sender; deploy the infrastructure.
14. [ ] **Owner: publish and test** — publish the code to both apps, start the timer once, and check the result. The 06:00-hour check also applies to a manual start, so test in that hour or wait for the morning run.

## Definition of done

- [ ] The fetcher's timer trigger builds the briefing and saves it as JSON in the `payloads` container under a timestamped key.
- [ ] The timer is set so the briefing is ready by 07:00 Belgian time in both summer and winter.
- [ ] The sender gets the message at 07:00 Belgian time in both summer and winter.
- [ ] The fetcher puts a message on the queue that holds no calendar data or secrets.
- [ ] The sender's Service Bus trigger loads the payload and renders the briefing.
- [ ] The sender mails the briefing through Gmail, and a redelivered message does not send it again.
- [ ] The seen Pokémon set IDs are kept in Blob Storage between runs.
- [ ] When the briefing cannot be made, the sender renders the fallback e-mail instead.
- [ ] A missing setting fails with a `MissingSettingError` that names the variable, and no connection string shows up in the logs.
- [ ] Tests cover both triggers, the storage code, and the queue message, without contacting Azure.
- [ ] Owner: `host.json` is added, and the code is published to both Function Apps.
- [ ] A run in Azure goes from the timer to a rendered briefing in the `payloads` container.
- [ ] The README describes the Azure flow and the new settings.
- [ ] `python -m src.preview_briefing` still works locally, and the output in `output/` is unchanged.
- [ ] `pytest` passes.
- [ ] No secrets are hardcoded or logged, and no out-of-scope files were created or changed.
- [ ] Every change is committed after approval, per the committing skill.
- [ ] The plan file is removed, unless the user asked to keep it.
