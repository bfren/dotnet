---
name: close-session
description: Check the PR, then merge it if you agree
when_to_use: Use before a PR merges, for "close the session", "wrap up", "end of session", "we're done here", /close-session.
---

# Close a work session

A session works on a branch named for its issue (`rules.md` - "Issues, branches and PRs") and ends in a PR. This skill runs once, before that PR merges, so anything it records lands in the PR. If everything passes and the user agrees, it merges the PR and runs `/sync-repo`. Read the repository's `CLAUDE.md` first: where it differs, it wins.

**Write no code.** The only things this skill may write are comments (`///` included), Markdown docs, the PR body and issue comments. Everything else is code: tests, project files, configuration and workflows too, however small the change. If anything needs code changed (a failing check, a review comment, a conflict, a decision only a new test would protect), don't write it or offer to: skip to the hand-over in step 4, and say which file needs what. The user has it done outside this skill, then runs `/close-session` again.

Running this skill is not a request to commit, push, merge or edit the PR (`rules.md` - "Before acting"). Each needs its own yes, at the step that asks for it, and a yes to one never covers another.

## 1. Gather

Work out the PR from this conversation, then check it against git and GitHub rather than trusting earlier messages, which may be out of date. The session's context is large by now and every turn re-reads all of it, so gather everything in ONE Bash call: run this block as it is, with `<pr>` and `<version>` filled in. `<version>` is the folder of 12 letters and digits in this skill's base directory (`.../dotnet/<version>/skills/close-session`), or `local` if it has none. Name the PR: without a number, `gh` uses whatever branch is checked out. Don't use a plan or todo tool (`update_plan`, `TodoWrite` or any other) for this skill: each update is another turn.

```bash
pr=<pr>; git fetch -q   # so origin/<base> below is current
echo "--- plugin: this copy <version>, main $(git ls-remote https://github.com/bfren/dotnet.git refs/heads/main | cut -c1-12)"
echo "--- branch"; git branch --show-current; git status -sb | head -5
echo "--- not pushed"; git log --oneline @{u}.. 2>&1
gh pr view $pr --json number,url,state,baseRefName,headRefOid,mergeStateStatus,closingIssuesReferences,comments,reviews,body -q '
  "--- PR #\(.number) \(.state) into \(.baseRefName): \(.url)",
  "latest commit: \(.headRefOid), merge state: \(.mergeStateStatus)",
  "closes: \([.closingIssuesReferences[] | "#\(.number)"] | join(" "))",
  "--- comments and reviews (\(.comments | length) + \(.reviews | length))",
  ((.comments + .reviews)[] | select(.body != "") | "\(.author.login): \(.body | gsub("\\s+"; " ") | .[0:150])"),
  "--- body", .body' 2>/dev/null || echo "--- gh pr view $pr failed: run it alone to see why"   # 2>/dev/null drops gh's hint for open PRs
base=$(gh pr view $pr --json baseRefName -q .baseRefName 2>/dev/null)
echo "--- commits (origin/$base..)"; git log --oneline "origin/$base.."
echo "--- checks"; gh pr checks $pr --json name,bucket -q '"passed: \([.[] | select(.bucket == "pass")] | length)", (.[] | select(.bucket != "pass" and .bucket != "skipping") | "\(.bucket): \(.name)")' 2>&1
echo "--- GitHub deletes merged branches: $(gh api 'repos/{owner}/{repo}' -q .delete_branch_on_merge)"
echo "--- unresolved threads"; gh api graphql -F owner='{owner}' -F repo='{repo}' -F pr=$pr -f query='query($owner:String!,$repo:String!,$pr:Int!){repository(owner:$owner,name:$repo){pullRequest(number:$pr){reviewThreads(first:100){nodes{isResolved path line comments(first:1){nodes{author{login} body}}}}}}}' -q '.data.repository.pullRequest.reviewThreads.nodes[] | select(.isResolved | not) | "\(.path):\(.line) \(.comments.nodes[0].author.login): \(.comments.nodes[0].body | gsub("\\s+"; " ") | .[0:150])"'
```

Reading the output:

- **Plugin:** if this copy isn't `local` and differs from `main`, this session runs an old copy of the skill, which may leave out a check or a question (bfren/dotnet#136). Tell the user before anything else: `/update-plugin` in bfren/dotnet, then a restart of the session, loads the new one. Then carry on.
- **Branch:** if the checkout is on another branch, another session may be working in it: don't switch, skip steps 2 and 3, and go to the hand-over in step 4: what is uncommitted or unpushed here isn't this PR's. "no upstream configured" under "not pushed" means the branch was never pushed.
- **PR:** if it has merged, say that this skill is for before the merge, suggest `/sync-repo`, and stop. If there is no PR yet, say so and offer to open one; on a yes, open it as `rules.md` says ("Issues, branches and PRs") and run the block again with its number, otherwise do step 2 and go to the hand-over in step 4.
- **Merge state:** `DIRTY` means the PR has conflicts, so it isn't ready to merge. `UNKNOWN` means GitHub hasn't worked it out yet: step 4 checks again.
- **Checks:** only the number that passed and any that didn't are listed. `pending` ones are waited for in step 4. "no checks reported" means no CI only if no workflow in `.github/workflows` runs on `pull_request` for this PR (mind branch and path filters): then report it as no CI, not as a failure. Otherwise the checks haven't started: see step 4.
- **Comments and threads:** each shows its first 150 characters. Read one in full only when that start shows it asks for something that has no answer below it.
- **Issues:** "closes" is GitHub's list, which is empty for a PR into a branch other than the default (such as `v1`), so look for `Closes #<issue>` in the body too. The issue the branch is named for must have one: if it doesn't, see step 3. Check that the PR finishes each issue it closes, from what the conversation already shows of it; run `gh issue view <issue> --json body` only for one it doesn't. If the PR doesn't finish one, note what is left for steps 3 and 4. If it's unclear why something in the branch was done, say so rather than guessing a reason.

## 2. Record major decisions

Only major decisions: a choice someone is likely to undo without knowing why, or an approach that was tried and dropped for a reason worth keeping. Leave out the small ones. Check the files, not your memory of them. The one-call limit is for step 1: a missing reason is worth the extra turn. For each, check the branch gives the reason in the first home that fits from `rules.md` - "Recording why", and if not, add it there on the branch:

- **About specific code, a project file or a workflow**: a comment on the test that fails if the decision is undone, or else beside the code.
- **A rule for this repository, or intended behaviour Claude would otherwise report or "fix"**: a line in its `CLAUDE.md`.
- **No code to put it beside** (something left out or removed, or a project-wide choice): a short design doc entry with the outcome, a sentence of why and the issue or PR link.
- **Settles a `decision` issue**: also check the issue has its "Decided: X, because Y" comment. If not, write it and ask "shall I post this on #<issue>?".
- **A rule that might hold in every .NET repository**: don't write it anywhere. List it in the hand-over in one line; only the user adds rules.

If anything was written, check with `git diff` that only comments and docs changed, and take out anything else you wrote. Then:

- **Any of it is in `src` or `apps`:** those files are the user's to commit (`rules.md` - "Before acting"). Commit nothing, do step 3, then go to the hand-over in step 4.
- **Otherwise:** list the files and ask "shall I commit and push these?". On a yes, stage them by name, commit with `git commit --author='Claude <noreply@anthropic.com>'` and a message in the `rules.md` form, and push. On a no, leave them: uncommitted work blocks the merge in step 4.

## 3. Check the PR body

The PR body is the history of the change, so it must be as `rules.md` says ("Issues, branches and PRs"). Compare it with the commits step 1 listed and with anything the session changed after the PR was opened. If something is missing or stale, write the corrected body as it says. Show the user what changes and ask "shall I update the PR body?"; on a yes, apply it with `gh pr edit <pr> --body-file <file>`; on a no, leave it. Either way, carry on to step 4. Only claim what the commits or a command show. If the PR doesn't finish an issue (step 1), say in the body what is left and ask the user whether to keep its `Closes #<issue>`. If the branch's issue has no `Closes` line, don't accept that, even if the body says `Part of #<issue>`: say what the issue still needs, if anything, and ask the user whether to add the line, moving what is left to a new issue, or leave it out.

## 4. Merge or hand over

If step 1 showed a check as `pending`, checks that haven't started or the merge state as `UNKNOWN`, or step 2 pushed a commit, those results are out of date. Wait for CI with `gh pr checks <pr> --watch`, run in the background, then run the step 1 block again. If a workflow should run but there are still no checks, wait a minute and try once more; if there are still none, that blocks the merge. If the merge state is still `UNKNOWN`, check it once more.

Then give the user a short summary:

- The PR link, its state and base, whether it has conflicts, and CI on its latest commit.
- Review threads still open, and anything uncommitted, unpushed or unpulled, with the file for each.
- What each issue still needs, if this PR doesn't finish it.
- Any issue to close by hand after the merge, because the PR goes into a branch other than the default and GitHub ignores `Closes` there.
- Rule ideas from step 2, one line each.
- Follow-ups, one line each.

The PR can merge only if ALL of these hold:

- it is open and its branch is checked out, with nothing uncommitted, unpushed or unpulled (`[behind N]` in step 1);
- every check on its latest commit passed or was skipped, or the repository runs no CI on PRs;
- the merge state is `CLEAN`;
- there are no unresolved threads, and no comment still asks for something;
- nothing needs code changed.

**If any doesn't hold, this is the hand-over:** end the summary with what blocks the merge and what would clear it, and stop. Don't ask to merge.

**If they all hold**, end the summary with "shall I merge #<pr> into `<base>`?". If GitHub doesn't delete merged branches here (step 1), ask "shall I merge #<pr> into `<base>` and delete `<branch>` on GitHub?" instead, because `/sync-repo` only tidies branches that are gone from GitHub. If `gh pr list --base <branch>` shows an open PR stacked on it, don't offer to delete it, as that could close the PR: say why it stays. Only a yes to this question allows the merge. On a no, stop: the next step is the user's.

On a yes, merge the commit that was checked, using its full SHA from the last run of the step 1 block, so a later push can't slip in:

```bash
gh pr merge <pr> --merge --match-head-commit <sha>
gh pr view <pr> --json state -q .state   # must print MERGED
```

Never add `--admin`, `--auto` or `--delete-branch` (which also switches the checkout). If the merge is refused or the state isn't `MERGED`, report what GitHub said and stop: don't retry it another way.

If the user agreed to deleting the branch, run `gh api -X DELETE 'repos/{owner}/{repo}/git/refs/heads/<branch>'` now.

## 5. Sync

Only after the state printed `MERGED`, wait for GitHub to delete the branch, checking every 5 seconds for up to a minute (skip this if the branch is staying):

```bash
for i in {1..12}; do sleep 5; git ls-remote --exit-code --heads origin refs/heads/<branch> >/dev/null; [ $? -eq 2 ] && echo gone && break; done   # 2: no such branch, so a network error doesn't count as gone
```

If it never prints `gone`, say so, tell the user to run `/sync-repo` once the branch has gone, and stop.

Then run the `dotnet:sync-repo` skill with the Skill tool and no argument. The yes to the merge covers it. Pass its report on to the user, with anything from the summary they still have to do, such as closing an issue by hand. End by suggesting `/clear` before the next task: a new task started in this session re-reads all of this one on every turn (bfren/dotnet#136).
