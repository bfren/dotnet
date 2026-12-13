---
name: close-session
description: Check CI and the PR before merging
when_to_use: Close a work session in a bfren .NET repository before its PR merges - check the branch, CI and review threads against git and GitHub, record the session's major decisions where they belong, and make sure the PR body is complete, then hand over. Run it once, before merging; after the merge, /sync-repo switches to main and deletes the branch. Use for "close the session", "wrap up", "end of session", "we're done here", /close-session.
---

# Close a work session

A session works on a branch named for its issue (`rules.md` - "Issues, branches and PRs") and ends in a PR. This skill runs once, before that PR merges, so anything it records lands in the PR. After the merge, `/sync-repo` switches back to `main` and deletes the branch. Read the repository's `CLAUDE.md` first: where it differs, it wins.

Running this skill is not a request to commit, push or edit the PR (`rules.md` - "Before acting"): ask before editing the PR body (step 3) and posting on an issue (step 2). Don't commit or merge anything.

## 1. Gather

Work out the issues, branch and PR from this conversation, then check each against git and GitHub rather than trusting earlier messages, which may be out of date. Name the PR in every command: without a number, `gh` uses whatever branch is checked out. If the branch has no upstream, `@{u}` fails: use `origin/<branch>..` instead.

```bash
git branch --show-current           # still the session's branch?
git status -sb                      # uncommitted work, and commits not pushed
git log --oneline @{u}..            # the unpushed commits themselves
gh pr view <pr> --json number,url,state,baseRefName,body
gh pr checks <pr>                   # CI on the PR's latest commit
gh issue view <issue> --json state,title,body
```

If the checkout is on another branch, another session may be working in it: don't switch, and say so in the hand-over. `gh pr checks` exits non-zero with "no checks reported" when the repository runs no CI on PRs (bfren/dotnet runs none): report that as no CI, not as a failure. If the PR has already merged, say that this skill is for before the merge, suggest `/sync-repo`, and stop. If there is no PR yet, say so and offer to open one; on a yes, open it as `rules.md` says ("Issues, branches and PRs") and carry on, otherwise skip the PR checks and step 3.

Also find review comments left open: `gh pr view <pr> --comments`, and for unresolved review threads

```bash
gh api graphql -f query='query($o:String!,$r:String!,$n:Int!){repository(owner:$o,name:$r){pullRequest(number:$n){reviewThreads(first:100){nodes{isResolved path line comments(first:1){nodes{body}}}}}}}' -f o=bfren -f r=<repo> -F n=<pr> -q '.data.repository.pullRequest.reviewThreads.nodes[] | select(.isResolved | not)'
```

Read each issue the PR closes: if the PR doesn't finish one, note what is left for steps 3 and 4. If it's unclear why something in the branch was done, say so rather than guessing a reason.

## 2. Record major decisions

Only major decisions: a choice someone is likely to undo without knowing why, or an approach that was tried and dropped for a reason worth keeping. Leave out the small ones. For each, use its home from `rules.md` - "Recording why":

- **About specific code**: check the code has a comment saying what and why. If not, add it on the branch.
- **Intended behaviour Claude would otherwise report or "fix"**: a line in the repository's `CLAUDE.md`, on the branch.
- **Settles a decision**: check the branch gives the design doc a short entry with the outcome, a sentence of why and the issue or PR link. If not, add it on the branch, unless the user docs, XML docs, a test or a code comment already say it.
- **A rule that might hold in every .NET repository**: don't write it anywhere. List it in the hand-over in one line; only the user adds rules.

Don't commit these changes: list them in step 4 and let the user decide. Code in `src` and `apps` is the user's to commit (`rules.md` - "Before acting").

## 3. Check the PR body

The PR body is the history of the change, so it must say what changed and why, and have `Closes #<issue>` for every issue the PR finishes. Compare it with the commits (`git log --oneline origin/<base>..`) and with anything the session changed after the PR was opened. If something is missing or stale, write the corrected body, keeping the rest of it, including its attribution line, as it is. Show the user what changes and ask "shall I update the PR body?"; on a yes, apply it with `gh pr edit <pr> --body-file <file>`. Only claim what the commits or a command show. If the PR doesn't finish an issue (step 1), say in the body what is left and ask the user whether to keep its `Closes #<issue>`.

## 4. Hand over

Give the user a short summary:

- The PR link, its state and base, and CI on its latest commit.
- Review threads still open, and anything uncommitted or unpushed (from steps 1 and 2), with the file for each.
- What each issue still needs, if this PR doesn't finish it.
- Rule ideas from step 2, one line each.
- Follow-ups, one line each.

End with the next step: merge the PR, then run `/sync-repo` to switch to `main` and delete the branch.
