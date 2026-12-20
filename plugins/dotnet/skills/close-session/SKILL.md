---
name: close-session
description: Check CI and the PR before merging
when_to_use: Close a work session in a bfren .NET repository before its PR merges - check the branch, CI and review threads against git and GitHub, record the session's major decisions where they belong, and make sure the PR body is complete, then hand over. Run it once, before merging; after the merge, /sync-repo switches to main and deletes the branch. Use for "close the session", "wrap up", "end of session", "we're done here", /close-session.
---

# Close a work session

A session works on a branch named for its issue (`rules.md` - "Issues, branches and PRs") and ends in a PR. This skill runs once, before that PR merges, so anything it records lands in the PR. After the merge, `/sync-repo` switches back to `main` and deletes the branch. Read the repository's `CLAUDE.md` first: where it differs, it wins.

Running this skill is not a request to commit, push or edit the PR (`rules.md` - "Before acting"): ask before editing the PR body (step 3) and posting on an issue (step 2). Don't commit or merge anything.

## 1. Gather

Work out the PR from this conversation, then check it against git and GitHub rather than trusting earlier messages, which may be out of date. The session's context is large by now and every turn re-reads all of it, so gather everything in ONE Bash call: run this block as it is, with `<pr>` filled in. Name the PR: without a number, `gh` uses whatever branch is checked out. Don't use a plan or todo tool for this skill: each update is another turn.

```bash
pr=<pr>; git fetch -q   # so origin/<base> below is current
echo "--- branch"; git branch --show-current; git status -sb | head -5
echo "--- not pushed"; git log --oneline @{u}.. 2>&1
gh pr view $pr --json number,url,state,baseRefName,headRefOid,mergeStateStatus,closingIssuesReferences,comments,reviews,body -q '
  "--- PR #\(.number) \(.state) into \(.baseRefName): \(.url)",
  "latest commit: \(.headRefOid[0:7]), merge state: \(.mergeStateStatus)",
  "closes: \([.closingIssuesReferences[] | "#\(.number)"] | join(" "))",
  "--- comments and reviews (\(.comments | length) + \(.reviews | length))",
  ((.comments + .reviews)[] | select(.body != "") | "\(.author.login): \(.body | gsub("\\s+"; " ") | .[0:150])"),
  "--- body", .body' 2>/dev/null || echo "--- gh pr view $pr failed: run it alone to see why"   # 2>/dev/null drops gh's hint for open PRs
base=$(gh pr view $pr --json baseRefName -q .baseRefName 2>/dev/null)
echo "--- commits (origin/$base..)"; git log --oneline "origin/$base.."
echo "--- checks not passing"; gh pr checks $pr --json name,bucket -q '.[] | select(.bucket != "pass" and .bucket != "skipping") | "\(.bucket): \(.name)"' 2>&1
echo "--- unresolved threads"; gh api graphql -F owner='{owner}' -F repo='{repo}' -F pr=$pr -f query='query($owner:String!,$repo:String!,$pr:Int!){repository(owner:$owner,name:$repo){pullRequest(number:$pr){reviewThreads(first:100){nodes{isResolved path line comments(first:1){nodes{author{login} body}}}}}}}' -q '.data.repository.pullRequest.reviewThreads.nodes[] | select(.isResolved | not) | "\(.path):\(.line) \(.comments.nodes[0].author.login): \(.comments.nodes[0].body | gsub("\\s+"; " ") | .[0:150])"'
```

Reading the output:

- **Branch:** if the checkout is on another branch, another session may be working in it: don't switch, and say so in the hand-over. "no upstream configured" under "not pushed" means the branch was never pushed.
- **PR:** if it has merged, say that this skill is for before the merge, suggest `/sync-repo`, and stop. If there is no PR yet, say so and offer to open one; on a yes, open it as `rules.md` says ("Issues, branches and PRs") and carry on, otherwise skip step 3.
- **Merge state:** `DIRTY` means the PR has conflicts, so it isn't ready to merge. `UNKNOWN` means GitHub hasn't worked it out yet: report that, and don't spend another turn checking again.
- **Checks:** nothing listed means every check passed. "no checks reported" means the repository runs no CI on PRs: report that as no CI, not as a failure.
- **Comments and threads:** each shows its first 150 characters. Read one in full only when that start shows it asks for something that has no answer below it.
- **Issues:** "closes" is GitHub's list, which is empty for a PR into a branch other than the default (such as `v1`), so look for `Closes #<issue>` in the body too. The issue the branch is named for must have one: if it doesn't, see step 3. Check that the PR finishes each issue it closes, from what the conversation already shows of it; run `gh issue view <issue> --json body` only for one it doesn't. If the PR doesn't finish one, note what is left for steps 3 and 4. If it's unclear why something in the branch was done, say so rather than guessing a reason.

## 2. Record major decisions

Only major decisions: a choice someone is likely to undo without knowing why, or an approach that was tried and dropped for a reason worth keeping. Leave out the small ones. Check the files, not your memory of them. The one-call limit is for step 1: a missing reason is worth the extra turn. For each, check the branch gives the reason in the first home that fits from `rules.md` - "Recording why", and if not, add it there on the branch:

- **About specific code, a project file or a workflow**: a comment on the test that fails if the decision is undone, or else beside the code.
- **A rule for this repository, or intended behaviour Claude would otherwise report or "fix"**: a line in its `CLAUDE.md`.
- **No code to put it beside** (something left out or removed, or a project-wide choice): a short design doc entry with the outcome, a sentence of why and the issue or PR link.
- **Settles a `decision` issue**: also check the issue has its "Decided: X, because Y" comment. If not, write it and ask "shall I post this on #<issue>?".
- **A rule that might hold in every .NET repository**: don't write it anywhere. List it in the hand-over in one line; only the user adds rules.

Don't commit these changes: list them in step 4 and let the user decide. Code in `src` and `apps` is the user's to commit (`rules.md` - "Before acting").

## 3. Check the PR body

The PR body is the history of the change, so it must say what changed and why, and have `Closes #<issue>` for every issue the PR finishes. Compare it with the commits step 1 listed and with anything the session changed after the PR was opened. If something is missing or stale, write the corrected body, keeping the rest of it, including its attribution line, as it is. Show the user what changes and ask "shall I update the PR body?"; on a yes, apply it with `gh pr edit <pr> --body-file <file>`. Only claim what the commits or a command show. If the PR doesn't finish an issue (step 1), say in the body what is left and ask the user whether to keep its `Closes #<issue>`. If the branch's issue has no `Closes` line, don't accept that, even if the body says `Part of #<issue>`: say what the issue still needs, if anything, and ask the user whether to add the line, moving what is left to a new issue, or leave it out.

## 4. Hand over

Give the user a short summary:

- The PR link, its state and base, whether it has conflicts, and CI on its latest commit.
- Review threads still open, and anything uncommitted or unpushed (from steps 1 and 2), with the file for each.
- What each issue still needs, if this PR doesn't finish it.
- Any issue to close by hand after the merge, because the PR goes into a branch other than the default and GitHub ignores `Closes` there.
- Rule ideas from step 2, one line each.
- Follow-ups, one line each.

End with the next step: merge the PR, then run `/sync-repo` to switch to `main` and delete the branch.
