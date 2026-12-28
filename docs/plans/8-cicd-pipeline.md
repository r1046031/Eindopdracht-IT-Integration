# Deploy to Azure on every push to main

Issue: https://github.com/r1046031/Eindopdracht-IT-Integration/issues/8

## Constraints and guidance

- Follow the rules in `AGENTS.md`. Its scope forbids GitHub Actions workflows and deployment scripts, but this issue asks for one. Approving this plan is the owner's explicit exception for `.github/workflows/deploy.yml` only.
- The agent does not deploy, run `az` or `func`, change `infra/`, or set GitHub secrets and variables. The owner does that.
- Follow the committing skill (`.agents/skills/committing/SKILL.md`) for every commit, and `clean-code` for the workflow and the documentation.
- **Sign-in: publish profiles.** OpenID Connect needs a role assignment for its identity, and `infra/main.tf` notes that this needs more rights than Contributor. The issue allows both methods. Each app has its own profile, stored as a GitHub secret.
- **Flex Consumption.** With a publish profile, `Azure/functions-action` needs `sku: flexconsumption`. `remote-build: true` lets Azure install `requirements.txt`, and `respect-funcignore: true` leaves out `infra`, `tests` and the other files in `.funcignore`.
- **No resource group setting.** The issue asks for one, but a publish profile already points to one app, so the workflow would never use it.

The workflow needs these GitHub settings:

| Name | Kind | Value |
|---|---|---|
| `FETCHER_FUNCTION_APP_NAME` | Variable | Name of the fetcher app |
| `SENDER_FUNCTION_APP_NAME` | Variable | Name of the sender app |
| `FETCHER_PUBLISH_PROFILE` | Secret | Full content of the fetcher's publish profile |
| `SENDER_PUBLISH_PROFILE` | Secret | Full content of the sender's publish profile |

## Implementation plan

1. [x] **Add `.github/workflows/deploy.yml`**
   - It runs on a push to `main`, with read-only repository permission. Runs wait for each other, so two deploys never overlap.
   - The `test` job sets up Python 3.11, installs `requirements.txt` and runs `pytest`.
   - The `deploy` job needs `test` to pass, and deploys the same code to the fetcher and the sender.
2. [x] **Update `README.md`** — list the variables and secrets above and where to get their values, describe the pipeline, and correct the status and scope texts that say nothing is published automatically.
3. [x] **Update `AGENTS.md`** — describe the workflow in the status, and note in the scope that this file exists but changes to it still need explicit permission.
4. [x] **Verify locally** — run `pytest`, check that the workflow is valid YAML, that `deploy` needs `test`, and that it holds no secret values or app names.
5. [ ] **Owner: prepare GitHub before merging** — check that both apps exist and that SCM basic authentication is on, download both publish profiles, and add the two variables and two secrets.
6. [ ] **Owner: check the first run after merging** — the run on `main` is green, and each app shows only its own function in the Azure portal.

Once deployed, the fetcher's timer is live: it runs every morning at 06:45 and the sender mails the briefing at 07:00.

## Definition of done

- [ ] A workflow in `.github/workflows/` runs on every push to `main`.
- [ ] The workflow runs `pytest`, and a failing test stops the deploy.
- [ ] A push to `main` deploys the current code to both Function Apps, and the run succeeds. This can only be checked after the merge.
- [x] No secret, connection string or key is in the workflow file. The README lists the GitHub secrets and variables the workflow needs.
- [x] `pytest` passes.
- [x] No secrets are hardcoded or logged, and no other out-of-scope files were created or changed.
- [ ] Every change is committed after approval, per the committing skill.
- [ ] The plan file is removed after the first successful run on `main`, unless the user asked to keep it.
