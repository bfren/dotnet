---
name: close-session
description: Close a work-item session in a bfren .NET repository - check the state of its issue, branch and PR against git and GitHub, make sure its decisions and lessons are recorded where they belong and the PR body is complete, switch back to main and delete the local branch once the PR has merged, and hand over. Run it before merging, so fixes land in the PR, and again after merging (or run /sync-repo) to switch to main and delete the branch. Use for "close the session", "wrap up", "end of session", "we're done here", /close-session.
---

# Close a work-item session

Each session works one issue on its own branch in the repository's checkout and ends in a stacked PR (`rules.md` - "One work item per session"). This skill closes that session. Read the repository's `CLAUDE.md` first: where it differs (e.g. Claude doesn't commit and the user commits and signs), it wins.

Running this skill is not a request to commit, push or edit the PR (`rules.md` - "Before acting"): ask before rebasing and pushing the branch (step 1), editing the PR body (step 3) and cleaning up (step 4). Don't commit or merge anything.

## 1. Gather

Work out the issue, branch and PR from this conversation, then check each against git and GitHub rather than trusting earlier messages, which may be out of date. Run the commands below in the repository's checkout, and name the PR: without a number, `gh` uses whatever branch is checked out. If the branch has no upstream, `@{u}` fails: use `origin/<issue>-<slug>..` instead.

```bash
git branch --show-current           # still the issue's branch?
git status -sb                      # uncommitted work, and commits not pushed
git log --oneline @{u}..            # the unpushed commits themselves
gh pr view <pr> --json number,url,state,mergedAt,baseRefName,body,reviewDecision
gh pr checks <pr>                   # CI on the PR's latest commit
gh issue view <issue> --json state,title
gh issue develop --list <issue>     # branches linked to the issue
```

If the checkout is on another branch, another session may be working in it: don't switch, and don't rebase or clean up (steps 1 and 4). Say so in the hand-over. `gh pr checks` exits non-zero with "no checks reported" when the repository runs no CI on PRs (bfren/dotnet runs none): report that as no CI, not as a failure.

Also find review comments left open: `gh pr view <pr> --comments`, and for unresolved review threads

```bash
gh api graphql -f query='query($o:String!,$r:String!,$n:Int!){repository(owner:$o,name:$r){pullRequest(number:$n){reviewThreads(first:100){nodes{isResolved path line comments(first:1){nodes{body}}}}}}}' -f o=bfren -f r=<repo> -F n=<pr> -q '.data.repository.pullRequest.reviewThreads.nodes[] | select(.isResolved | not)'
```

If the PR is still open, check the branch still sits on its base: `git fetch`, then `git merge-base --is-ancestor origin/<base> HEAD`. If not (the PR below got new commits, or merged and GitHub retargeted this one), ask "shall I rebase `<issue>-<slug>` onto `origin/<base>` and push it with `--force-with-lease`?" and do it only on a yes (`rules.md` - "Issues, branches and stacked PRs"). If the checkout has uncommitted changes, say so in the question. Skip this check for a merged or closed PR: its base branch may have been deleted, and there is nothing left to push.

If the PR is still open, check it was reviewed against the rules. The `review` skill (`/dotnet:review`) posts its findings as a PR comment whose first line is `<!-- dotnet:review <sha> -->`, naming the commit it reviewed. Find the latest one and the PR's head:

```bash
gh pr view <pr> --json headRefOid -q .headRefOid
gh pr view <pr> --json comments -q '[.comments[].body | select(startswith("<!-- dotnet:review "))] | last // "" | split(" ")[2] // ""'
```

The second prints nothing when there is no review comment. If it names an ancestor of the head and every commit since (`git log --format=%s <reviewed>..<head>`) ends `from the review of #<pr> - #<issue>`, those commits fix that review's findings: the review counts, so list them and carry on without asking. Otherwise, if there is no such comment, or it names a different commit from the head, ask "#<pr> has no review of its latest commit `<short sha>`: shall I run `/dotnet:review` first, or carry on?" When it names an older commit, say what came after it: `git log --oneline <reviewed>..<head>` if the reviewed commit is an ancestor of the head, otherwise that the branch was rebased since the review (which also gives a new head even when nothing else changed). On "review", run the `review` skill and come back here afterwards. Skip this check for a merged or closed PR: it is too late for the review to change it.

Earlier sessions may have ended without this skill, so also look at the repository's other local branches (`git branch`): for each `<issue>-<slug>` one, check its PR's state. Note any whose PR has merged for step 4; leave the rest alone.

Read the issue too: if this PR doesn't finish it, note what is left for step 3 and step 5. If it's unclear why something in the branch was done, say so rather than guessing a reason.

## 2. Record decisions and lessons

List the choices this session made that someone might undo, and the approaches it tried or seriously considered and dropped (a reverted commit, a fix that didn't work, an option rejected after testing). For each:

- **About specific code**: check the code has a comment saying what and why. If not, add it on the issue's branch. If the PR has already merged, the comment is a follow-up for a new branch (step 5).
- **A lasting rule for every .NET repository**: it belongs in `plugins/dotnet/rules.md` in bfren/dotnet. That is another work item, so don't change it here: give the user a brief for a new session (`rules.md` - "One work item per session").
- **A rule for this repository only**: add it to the repository's `CLAUDE.md` on the issue's branch. If the PR has already merged, the branch is about to be deleted (step 4), so it is a follow-up for a new branch instead (step 5).
- **Needed by a follow-up**: put it in that follow-up's brief (step 5).

If the PR settles a decision issue (labelled `decision`, `rules.md` - "Issues, branches and stacked PRs"), check that its commits write the outcome, with a short why and a link to the issue, into `rules.md`, a skill, the repository's `CLAUDE.md` or a design doc, and remove any `Open: #<issue>` pointer. If they don't, add it on the issue's branch before the PR merges and closes the issue; if it has already merged, it is a follow-up (step 5). Also check the issue ends with a `Decided: <outcome>, because <why>` comment (`gh issue view <issue> --comments`). If it doesn't, draft one from the session and ask "shall I post this on #<issue>?", posting it only on a yes.

If none fits, leave it out. Don't commit these changes: list them in step 5 and let the user decide.

## 3. Check the PR body

The body must say what changed and why, which PR it stacks on (or that it is based on `main`), and `Closes #<issue>`. Compare it with the commits (`git log --oneline origin/<base>..`) and with anything the session changed after the PR was opened. If something is missing or stale, write the corrected body, keeping the rest of it, including its attribution line, as it is. Show the user what changes and ask "shall I update the PR body?"; on a yes, apply it with `gh pr edit <pr> --body-file <file>`. Only claim what the commits or a command show. If the PR's base isn't `main` and `gh issue develop --list <issue>` doesn't list its branch, nothing on GitHub links the PR to its issue until it is retargeted: say so in the hand-over (step 5). If the PR doesn't finish the issue (step 1), say in the body what is left and ask the user whether to keep `Closes #<issue>`. A merged PR's body is left alone.

## 4. Clean up

Only once the PR has merged (`state` is `MERGED`):

- Check the branch has nothing uncommitted or unpushed (step 1). If it has, stop and ask.
- Ask "shall I switch to `main` (or the maintenance branch the stack is on, such as `v1`) and delete `<issue>-<slug>`?" On a yes:

```bash
git switch main                    # or the maintenance branch the stack is on, such as v1
git pull
git branch -D <issue>-<slug>       # -D: squash and rebase merges leave the branch looking unmerged
git fetch --prune
```

If the PR hasn't merged, leave the branch checked out and say so.

Offer the same clean-up, with the same checks, for the other local branches step 1 found whose PRs have merged, listing each one. They aren't checked out, so only `git branch -D` is needed.

## 5. Hand over

Give the user a short summary:

- The PR link, its state and base, and CI on its latest commit.
- Review threads still open, and anything uncommitted or unpushed (from step 1 and step 2), with the file for each.
- Whether the branch was deleted or left, and why, and the same for any other branches from step 4.
- What the issue still needs, if this PR doesn't finish it.
- Follow-ups: one line each. Work that needs its own issue gets a brief for a new session, naming the repository, the issue (or what it should say), the branch to cut from, and what done looks like.

If the PR is still open, end with the next step: merge it, then run `/close-session` again (or `/sync-repo`) to switch to `main` and delete the branch. Notes and PR-body fixes made now land in the PR; after it merges they become follow-ups for a new branch.
