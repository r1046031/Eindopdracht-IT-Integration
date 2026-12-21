---
description: Push the current issue branch and open a pull request into main. Never merges.
---

Typing `/end` is the user's permission for exactly two actions: one `git push` of the current branch and one new pull request into `main`. It allows nothing else.

1. Read `AGENTS.md` and follow it.
2. Run `git branch --show-current`. If the branch is `main`, stop and tell the user: `/end` only pushes an issue branch, never `main`.
3. Run `git status --short`. If there are uncommitted changes, stop and tell the user: only committed work is pushed.
4. Find the issue from the number at the start of the branch name (for example `12-...`) and read its title with `gh issue view <number>`. If the branch has no number, ask the user which issue the pull request is for.
5. Push the branch: `git push`, or `git push -u origin <branch>` when it has no upstream yet.
6. Check for an open pull request for this branch with `gh pr view`. If one exists, stop after the push and give the user its link.
7. Otherwise open one with `gh pr create --base main`:
   - Title: the issue title.
   - Body: a short summary of the change, from `git log main..HEAD`, ending with `Closes #<issue number>`.
   - No `Co-Authored-By` trailer and no AI attribution of any kind.
8. Give the user the link to the pull request.

Never merge the pull request, never push to `main`, and never edit the issue: the user merges it.
