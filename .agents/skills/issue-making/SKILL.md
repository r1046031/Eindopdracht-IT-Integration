---
name: issue-making
description: Draft and create one GitHub issue for this repository and add it to the GitHub project, with one approval gate before anything is posted. USE FOR: "make an issue", "create an issue", "add a ticket", "log a bug", "open a task/feature for ...". DO NOT USE FOR: reading, searching or editing existing issues, pull requests, or committing (use committing).
---

# Issue Making

Turn a user request into one GitHub issue in this repository and add it to the GitHub project with its fields set. First ask the questions the issue needs, then show the full draft. Only an explicit approval creates it.

## When to Use

- The user asks to make, create or log an issue, ticket, bug, task or feature.

## When Not to Use

- Reading, searching, editing or closing existing issues. Existing issues are never edited unless the user asks for that specific edit.
- Issues in any other repository or tracker. This project uses GitHub issues only.

## Fixed values

| Field | Value |
|---|---|
| Repository | `r1046031/Eindopdracht-IT-Integration` |
| Project | "IT Integration Eindproject", user project `1` of `r1046031` (id `PVT_kwHOCu_wks4BwqED`) |
| Title | concise but clear, in English, sentence case |
| Description | the template below, in English |
| Label | from the type: `Bug` → `bug`, `Feature` → `enhancement`, `Task` → no label |
| Status | `Open` |
| Priority | `P0`, `P1` or `P2`, as asked |
| Size | `XS`, `S`, `M`, `L` or `XL`, as asked |
| Estimate, Start date, Target date | never set: issues get no time estimate |
| Assignee, milestone | none, unless the user names one |

## Questions to ask

Always ask these in one button prompt, even when the request seems to answer them. Give your recommendation as the first option.

| Question | Options |
|---|---|
| Type | `Task`, `Bug`, `Feature` |
| Priority | `P0` (urgent), `P1` (normal), `P2` (later) |
| Size | `XS`, `S`, `M`, `L`, `XL` (a button prompt shows at most four options: offer the four that fit best, the user can type the fifth) |

Never ask for a duration, estimate or date.

## Description template

```markdown
<What the problem is, or what the feature should be, in detail: the current behaviour, the wanted behaviour, and the parts of the briefing system it touches.>

## Definition of done
- [ ] <Verifiable completion criterion>
- [ ] `pytest` passes.
```

The description has exactly these two parts: the detailed text, then the definition of done. No other headings. Always end the definition of done with the `pytest` item. When the briefing output changes, add `python -m src.preview_briefing` shows the change in `output/` before it.

## Project fields

Set the fields with the GitHub CLI after the issue exists. This needs `gh` logged in with the `project` scope (`gh auth status` lists the token scopes). If the scope is missing, ask the user to run `gh auth refresh -h github.com -s project` in a normal terminal, and until then tell them which values to set by hand.

| Field | Field ID | Options (option ID) |
|---|---|---|
| Status | `PVTSSF_lAHOCu_wks4BwqEDzhulcPM` | `Open` (`61e4505c`), `In progress` (`47fc9ee4`), `Done` (`98236657`), `Blocked` (`6a8029c3`) |
| Priority | `PVTSSF_lAHOCu_wks4BwqEDzhulcX0` | `P0` (`79628723`), `P1` (`0a877460`), `P2` (`da944a9c`) |
| Size | `PVTSSF_lAHOCu_wks4BwqEDzhulcX4` | `XS` (`6c6483d2`), `S` (`f784b110`), `M` (`7515a9f1`), `L` (`817d0097`), `XL` (`db339eb2`) |

If an ID is rejected, the project changed: read the current IDs with `gh project field-list 1 --owner r1046031 --format json` (read-only) and tell the user.

```bash
PROJECT=PVT_kwHOCu_wks4BwqED
ITEM=$(gh project item-add 1 --owner r1046031 --url <issue URL> --format json --jq .id)
gh project item-edit --project-id $PROJECT --id $ITEM --field-id <field ID> --single-select-option-id <option ID>
```

Run `item-edit` once each for Status, Priority and Size. Verify with:

```bash
gh project item-list 1 --owner r1046031 --format json \
  --jq '.items[] | select(.content.number == <number>) | {status, priority, size}'
```

## Workflow

1. **Gather context.** Read the user's request and, when needed, the relevant code, so the description and definition of done are concrete. When it is unclear what needs to happen, follow the [grill-me skill](../grill-me/SKILL.md) to question the user until the issue can be drafted without guessing. Check for a duplicate with `gh issue list -R r1046031/Eindopdracht-IT-Integration --search "<keywords>"`.
2. **Ask the questions.** Ask type, priority and size in one button prompt.
3. **Draft the issue.** Show the draft in the chat as plain Markdown: title, label, status, priority, size and the full body. Do not create anything yet.
4. **Ask for approval.** Use the button prompt with one yes/no question. On no, apply the user's changes and ask again, or stop if they cancel.
5. **Create the issue.** Write the body to a file in the scratchpad and run `gh issue create -R r1046031/Eindopdracht-IT-Integration --title "<title>" --body-file <file>`, adding `--label <label>` for a bug or feature. No assignee.
6. **Add it to the project.** Add the issue with `gh project item-add`, then set Status, Priority and Size as described in "Project fields" and verify them.
7. **Report.** Give the issue number and URL, the values set, and any field that could not be set. Mention the branch name to use for it: `<number>-<short-slug>`. Do not create the branch: that needs separate permission.

## Validation

- [ ] Type, priority and size were asked with the button prompt; no estimate or date was asked or set.
- [ ] The user approved the draft before anything was posted.
- [ ] The body has exactly two parts: the detailed description, then `## Definition of done` ending with the `pytest` item.
- [ ] The issue is in `r1046031/Eindopdracht-IT-Integration`, in English, with the label matching its type and no assignee.
- [ ] The issue is in the project with Status `Open` and the chosen Priority and Size, verified with `gh project item-list`.
- [ ] No existing issue was edited.
- [ ] Any field a command could not set is reported to the user, not claimed as done.

## Common Pitfalls

| Pitfall | Solution |
|---|---|
| Inferring type, priority or size from the request | Always ask them with the button prompt. |
| Setting Estimate, Start date or Target date | Leave them empty; issues get no time estimate. |
| Adding sections such as `Requirements` or `Steps` | Keep only the detailed description and the definition of done. |
| A short, vague description | Describe the problem or feature in detail: current behaviour, wanted behaviour, and the affected parts. |
| Creating the issue but not adding it to the project | Always run `item-add` and set the three fields. |
| Passing the body inline with quotes and backticks | Write it to a scratchpad file and use `--body-file`. |
| Editing an older issue to match the new format | Never edit existing issues unless the user asks for that specific edit. |
| Creating the branch for the new issue | Only suggest its name; branching needs separate permission. |
| A vague title such as `Fix bug` | Name the subject and the change, e.g. `Send the briefing through a Teams channel`. |
