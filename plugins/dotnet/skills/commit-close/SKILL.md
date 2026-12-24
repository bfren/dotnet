---
name: commit-close
description: Commit in batches, then close the session and merge
when_to_use: Run the dotnet:commit skill and then the dotnet:close-session skill for the uncommitted changes in a bfren .NET repository, in one go - once the user has agreed the batches, commit them, push the branch, open or update its PR, do the close-session checks, and if they pass merge the PR and run /sync-repo, without asking again. Commits, pushes and merges, so it runs only when the user types /dotnet:commit-close, never on Claude's own initiative.
argument-hint: "[any notes on how to split]"
disable-model-invocation: true
---

# Commit, then close the session

Run `dotnet:commit`, then `dotnet:close-session`, each loaded with the Skill tool and followed in full, with the changes below. Read the repository's `CLAUDE.md` first: where it differs, it wins.

The request: $ARGUMENTS

## What running this skill allows

The user typing `/dotnet:commit-close` is their explicit request, for the changes in the plan they agree to and nothing else, to do what `rules.md` ("Before acting") and the two skills otherwise leave to them:

- commit every batch, the user's own edits in `src` and `apps` included;
- push the branch, and open its PR or edit its body;
- commit and push the comments and docs `close-session` writes;
- merge that PR once everything `close-session` checks holds, then run `/sync-repo`.

Everything else in `rules.md` still holds: never tag or publish, never force-push or push to `main`, never `git add -A`, and ask before deleting files or branches, resetting history or changing CI workflows.

The user agreeing the batch plan is the only time this skill waits for them, unless a step below says to stop or ask.

## 1. `dotnet:commit`

- **Its steps 1 to 3** are unchanged. Every stop in step 1 still applies, and nothing is staged or committed until the user agrees the plan in step 2.
- **Its steps 4 and 5:** after staging a batch and checking `git diff --cached --stat` shows exactly that batch, commit it yourself with `git commit -m "<message>"`, ending the message with the session's attribution line, if it has one. Don't set the author: the changes are mostly the user's. Before every commit, check `git branch --show-current` is still the branch the plan was made on; if not, stop and tell the user. Then go straight on to the next batch.
- **Its step 6** is unchanged. If it stops (the branch is `main`, the push is rejected, the branch has only merged or closed PRs), this skill stops there too.

## 2. `dotnet:close-session`

Follow it for the PR step 1 pushed to. It still writes no code. The answer to these of its questions is already yes, so do each without asking:

- "shall I commit and push these?" (its step 2). Comments it added in `src` or `apps` are covered too: commit them and carry on, not to the hand-over.
- "shall I update the PR body?" (its step 3).
- "shall I merge #<pr> into `<base>`?" (its step 4), only when ALL its conditions hold. Step 2 or 3 here may have pushed, so wait for CI on the latest commit first, as its step 4 says.

Everything else in it still stops or asks:

- If any merge condition doesn't hold, give its hand-over and stop. Don't fix a failing check or merge another way.
- Deleting the branch on GitHub, where GitHub doesn't delete merged branches: merge without deleting it, and say so.
- A PR that doesn't finish an issue it closes, a missing `Closes` line, and posting a "Decided" comment on an issue: ask, as it says.

After the merge, its step 5 runs `/sync-repo` as usual.

Finish with one short summary: the commits made, which files were left out and why, that only the final tree was tested, what `close-session` recorded or changed, the PR's link and that it merged, and what `/sync-repo` did.
