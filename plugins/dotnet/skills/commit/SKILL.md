---
name: commit
description: Stage changes in batches with commit messages
when_to_use: Sort the uncommitted changes in a bfren .NET repository into one or more batches, each with a commit message that references its issue, then stage one batch at a time so the user can copy the message and commit it themselves, then push the branch and open its PR or bring the open one up to date. Never commits. Use for "commit this in batches", "stage the commits", "what should the commits be", /dotnet:commit.
argument-hint: "[any notes on how to split]"
---

# Stage uncommitted work in batches

This skill turns a session's uncommitted changes into a short series of commits. First it proposes the whole list of batches and their messages, and stages nothing until the user agrees. Then it stages the batches one at a time and gives each one's message, and the user commits each batch themselves. Once the last batch is committed, it pushes the branch and opens a PR, or updates the one already open. Read the repository's `CLAUDE.md` first: where it differs, it wins.

The request: $ARGUMENTS

Running this skill is the user's request to stage files, their own edits in `src` and `apps` included, one batch at a time, and once every batch is committed, to push the branch and open its PR or edit the open PR (step 6). It is not a request to commit (`rules.md` - "Before acting"): never run `git commit`, `git stash` or `git reset --hard`, and never force-push or push to `main`.

## 1. Gather

```bash
git branch --show-current       # <issue>-<slug> names the main issue
git status --porcelain          # every uncommitted file, untracked ones included
git diff --cached --stat        # anything already staged
git diff                        # what changed in tracked files
git log --format=%s -20         # recent messages, to match their style and avoid repeating one
```

Read each untracked file too: `git diff` doesn't show them.

Stop before proposing anything if:

- **The branch is wrong.** Other sessions may share this checkout and switch its branch. If it isn't the branch this session's work was meant for, say so and wait.
- **Something is already staged.** List the staged files and ask whether to leave them for the user to commit first, or to unstage them (`git restore --staged <file>`) and include them in the batches.
- **Files changed that this conversation didn't touch.** List them and ask whether they belong in these batches or are someone else's work to leave alone.

## 2. Propose the batches

Use the conversation and the diff to find what each change was for. A batch is one change a reader would want to see on its own, so:

- Keep code, the tests for it, test helpers, and docs or recorded decisions in separate batches, unless they're small and only make sense together.
- Split unrelated changes in `src`, even in the same session: a fix, a rename and a new feature are three batches.
- Order the batches so each commit builds on its own: code before the tests that use it, a test helper before the tests that need it, docs last.
- One batch is fine when the work is one change.

Usually a batch is whole files. When a file holds changes for two batches, stage only its hunks for the first (step 3) and say so in the plan.

Each message follows `rules.md`: it says what changed and why, starts with an -ing verb, and ends with ` - #<issue>`. Take the issue from the branch name, and add any other issue the conversation tied that change to (` - #38 #78`). Changes made to answer a review say so before the issue: `..., from the review of #79 - #38`. Name what changed, not just the area: "Adding decimal and double route parameter types - #50", not "Updating ParamTypes - #50". Examples from bfren/merlin, one batch each:

```
Adding decimal and double route parameter types - #50
Adding TestCulture.SetDefault and a non-parallel collection for tests that change F.DefaultCulture - #50
Testing that decimal and double parse by F.DefaultCulture and ignore the current culture - #50
Recording the #50 decision: decimal and double are built-in param types, and numbers parse by F.DefaultCulture - #50
```

If the branch is `main` or names no issue and the conversation names none either, ask which issue the work is for rather than leaving it out.

Show the plan as a numbered list: each batch's message, then its files (and which hunks, for a split file). Leave out files that shouldn't be committed (build output, secrets, scratch files), and say which and why. Then stop and ask the user to agree to it or change it. Stage nothing until they agree; if they change it, show the new plan and ask again.

## 3. Build and test

Once the plan is agreed, and if any batch touches code or tests, build and test the finished working tree once before staging the first batch:

```bash
dotnet build
dotnet test
```

Run `dotnet test` in the background if it may take more than two minutes. If either fails, stop and report it with the output; stage nothing. Skip this if the user says the tests were already run on this exact tree. Intermediate commits aren't checked, so say at the end that only the final tree was tested.

## 4. Stage one batch

Stage only the batch's files, by name:

```bash
git add -- <file> <file>
```

Never `git add -A`, `git add .` or `git add -u`. Stage a deleted file by name too: `git rm -- <file>`. For a split file, `git add -p` is interactive and won't run here: write the batch's hunks from `git diff -- <file>` to a patch in the scratchpad and stage them with `git apply --cached --recount <patch>` (`--recount` fixes the line counts in a hunk you cut in two). An untracked file has no diff until `git add -N <file>` tells git about it without staging its content.

Then check that what is staged is exactly the batch:

```bash
git diff --cached --stat
```

Show the staged files and the message in its own code block, so the user can copy it:

```text
Adding decimal and double route parameter types - #50
```

Then wait for the user to commit it.

## 5. Next batch

When the user says it's committed, check it before staging the next batch:

```bash
git branch --show-current       # still the same branch
git diff --cached --stat        # should print nothing
git log -1 --format=%s          # the commit the user made
```

If the branch has changed, stop and tell the user. If something is still staged, the commit didn't happen: say so and wait. If the user changed the message or the files, carry on from what was committed: look at `git status --porcelain` again and adjust the remaining batches if they no longer fit.

Repeat step 4 until every batch is committed. Then run `git status --porcelain`: it should list only the files left out on purpose. Go on to step 6.

## 6. Push and open or update the PR

Don't ask first: pushing and the PR are the expected end of this skill. If the branch is `main`, stop and ask instead (`rules.md` - "Before acting").

Push the branch, setting its upstream the first time:

```bash
git push -u origin HEAD
```

Never force-push. If the push is rejected because the remote branch has commits this one doesn't, stop and report it: don't pull, rebase or merge.

Then find the branch's PR. Name the branch: without it, `gh` uses whatever is checked out.

```bash
gh pr list --head <branch> --state all --json number,url,state,baseRefName,title,body
```

- **No PR:** open one into the branch this one was cut from: `main`, unless the conversation says the user stacked it on another branch (`rules.md` - "Issues, branches and PRs"). If that is unclear, ask. Write the body to a file in the scratchpad and run `gh pr create --base <base> --head <branch> --title "<title>" --body-file <file>`. The title says what the PR changes, in the style of the commit messages without the issue number. The body says what changed and why, has `Closes #<issue>` for every issue the PR finishes, and ends with the session's attribution line, if it has one.
- **An open PR:** compare its title and body with every commit on the branch (`git log --oneline origin/<base>..`). If the new commits leave them incomplete or stale, write the corrected body, keeping the rest of it as it is, its attribution line included, and apply it with `gh pr edit <pr> --body-file <file>` (add `--title` if the title no longer fits). Only claim what the commits show. If nothing needs changing, leave the PR alone.
- **Only merged or closed PRs:** the branch's earlier work has already merged or been dropped. Stop and ask whether to open a new PR.

Finish with a short summary: every batch is committed, which files were left out and why, that only the final tree was tested, and the PR's link, saying whether it was opened, updated (and what changed) or left as it was.
