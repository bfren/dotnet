---
name: task-to-pr
description: Turn a task into a reviewed PR
when_to_use: Take one task in a bfren .NET repository from request to a reviewed PR - issue, branch, code and tests, commits, PR, then up to 3 review rounds, each by a fresh Sonnet agent that posts inline comments, which get fixed, answered and resolved. Accepts an issue number or URL, plain text, the task discussed in the chat, or a PR link to continue an open PR. Commits, pushes and posts on GitHub, so it runs only when the user types /dotnet:task-to-pr, never on Claude's own initiative.
argument-hint: "[<issue> | <pr url> | <task>]"
disable-model-invocation: true
---

# Turn a task into a reviewed PR

Take one task from request to a clean, reviewed PR, and leave the PR open for the user to merge. Read the repository's `CLAUDE.md` first: where it differs from `rules.md`, it wins, and the behaviour it lists as intended is not a finding.

The request: $ARGUMENTS

## What running this skill allows

The user typing `/dotnet:task-to-pr` is their explicit request, for this task only, to do what `rules.md` ("Before acting") otherwise leaves to them:

- write and change code in `src` and `apps`, not only tests and benchmarks;
- commit every file this task changes, `src` and `apps` included, with Claude as the author;
- push the task's branch, open its PR and edit its body;
- post reviews on the PR, reply to its comments and resolve its threads.

Everything else in `rules.md` still holds: never merge, tag or publish, never force-push or push to `main`, stage only files this task changed (no `git add -A`), and ask before deleting files or branches, resetting history or changing CI workflows.

## 1. Get the task

- **A link to an open PR:** continue that PR and open no new one. The task is what is still open on it: read it with `gh pr view <n> --comments`. In step 2, switch to the PR's branch; create no branch. Skip step 3. In step 4, fill the decisions list from findings already rejected on the PR, start the round counter at 1, as for a new PR, do 4b and 4c first, then go on with 4a.
- **An issue number or URL:** `gh issue view <n> --comments`. An issue in another repository's tracker that you have no tool for: ask the user to paste it. Never guess what an issue says.
- **Plain text, or no argument:** the task is that text plus what the conversation discussed. Find or create its issue as `rules.md` says ("Issues, branches and PRs").

Restate the task in one or two sentences and give the plan in plain words. Say that it includes changing code in `src`, committing, pushing the branch, opening the PR, posting reviews, and replying to and resolving comments on GitHub. Give the cost too: up to 3 review rounds, each one Sonnet review agent plus the `/code-review` agent it runs. Wait for the user's go, then carry out the plan. Ask before widening its scope.

## 2. Branch

Work in the current checkout, following `rules.md` ("Issues, branches and PRs"), not a worktree: the other skills and `/sync-repo` all work on the checkout, and one task runs at a time.

- Already on the task's branch (for a PR being continued, its `headRefName`): stay on it.
- Otherwise, if `git status --porcelain` shows uncommitted changes, ask before switching: they would move with you. Then cut the branch: `git switch main`, `git pull`, `git switch -c <issue>-<slug>`. For a PR being continued: `git fetch`, then `git switch <headRefName>`.
- If the checked-out branch has an open PR for other work, don't switch yet: ask the user which of the `rules.md` options they want.
- Other sessions may share this checkout and switch its branch. Before every commit and push, check `git branch --show-current` is still the task's branch; if not, stop and tell the user.

## 3. Implement and open the PR

- Implement the task, following `rules.md`: a bug fix starts with a failing test, a feature gets its tests, `///` comments through the `xml-docs` skill, Wrap code through the `wrap` skill.
- Build with `-warnaserror` and run the tests as `rules.md` says ("Building and testing"). Gate on the exit codes, and fix everything they report.
- Commit in the batches the `commit` skill describes (code, then tests, then docs), each message in the `rules.md` form ending with ` - #<issue>`, staging files by name. Then push with `git push -u origin HEAD`.
- Write the body to a file in the scratchpad and open the PR with `gh pr create --base main --head <branch> --title "<title>" --body-file <file>`. The body says what changed and why, how it was tested, has `Closes #<issue>`, and ends with the session's attribution line, if it has one.
- Never leave `Closes #<issue>` out on your own judgement. If the PR won't finish the issue, say what is left and ask the user before opening it: keep `Closes` and move what is left to a new issue, or write `Part of #<issue>` instead.

## 4. Review loop

Keep a round counter, starting at 1, and a list of **decisions**: findings you rejected, each with the reason.

### 4a. Review with a fresh Sonnet agent

Each round, start a NEW agent with the Agent tool: `subagent_type: "general-purpose"`, `model: "sonnet"`, never a fork, so it reviews with fresh eyes and runs on Sonnet, not Opus. Wait for its answer. If the Agent tool is not available, review the diff yourself and say in the report that the review was not independent.

Its prompt, with the placeholders filled in and no limits of your own added on cost, agents or `/code-review`, unless the user set them for this task:

> Review PR `<url>`. The code is checked out at `<repository path>`, on the PR's branch; work there. This is review round `<N>`. Change no code, and commit or push nothing. The user approved posting this review on the PR.
> 1. Load the `dotnet:review` skill with the Skill tool and follow its steps 1 to 3 for PR `<n>`, then post the findings as below instead of its step 4. Do not offer fixes. In every review body, even with no findings, name the `rules.md` sections you checked and say which of the skill's checks ran, were skipped or failed, and why.
> 2. These decisions are already made. Do not report them again unless you have a new concrete case: `<decisions list, or "none">`.
> 3. Put all blocking and Lean findings in ONE GitHub review with event `COMMENT`, as the JSON `{"event":"COMMENT","body":"...","comments":[{"path":"...","line":N,"side":"RIGHT","body":"..."}]}`. One inline comment per finding, on the line it is about (`start_line` plus `line` for a range). Every comment body starts with `**dotnet:review (round <N>): <Rules|Correctness|Lean> <number>**`, then gives the four parts of the finding (problem, rule or reason, fix, if we skip it). The first line of the review body is `dotnet:review (round <N>)`. The second is `Automated review by a Claude agent, posted from the user's account. PR #<n>, commit <short sha>.`, with the commit you reviewed. Then comes `What this change does:`, and the verdict line ends it. Put the nits in one line in the review body, and the "To confirm by running" items there too, each with the run that settles it.
> 4. GitHub rejects the whole review if one comment sits on a line that is not part of the PR diff. Check each line against `gh pr diff <n>`. A finding outside the diff goes on the nearest changed line it belongs to, or into the review body.
> 5. No blocking or Lean findings: post a review whose first line is `dotnet:review (round <N>): no findings.`, with the same second line, then the checks from point 1 and any nits, possible new issues and runs to confirm.
> 6. Post the review with three separate commands, never joined into one:
>    - write the JSON to `review-pr<n>-round<N>.json` in your scratchpad;
>    - read the file back, and check that its first two lines name round `<N>`, PR `<n>` and the PR's head commit (`gh pr view <n> --json headRefOid`). If not, don't post it: put it right and check again;
>    - run `gh api repos/{owner}/{repo}/pulls/<n>/reviews --input <file>`.
> 7. If permission for any of these commands is refused, stop: don't try again or post it another way. Answer with the exact refusal and the whole review, with the path and line of each comment. Give the review you wrote, never one read from a file: other agents share the scratchpad, so a file there may hold another PR's review.
> 8. Otherwise, answer with the number of findings in each group, the review URL, and whether `/code-review` ran and at what level.

If posting was refused, stop the loop. Give the user the exact refusal and the findings, and post the review only if they ask.

### 4b. Collect everything open

Collect review threads, review bodies and PR comments from every author, not only the review agent's.

```bash
gh api graphql -F owner='{owner}' -F repo='{repo}' -F pr=<n> -f query='
query($owner:String!,$repo:String!,$pr:Int!){repository(owner:$owner,name:$repo){pullRequest(number:$pr){
  reviewThreads(first:100){nodes{id isResolved isOutdated path line
    comments(first:50){nodes{author{login} body url}}}}
  reviews(first:50){nodes{author{login} body state submittedAt url}}
  comments(first:100){nodes{author{login} body createdAt url}}}}}'
```

- Unresolved `reviewThreads`: every one needs an answer.
- Review bodies and plain PR comments: every one that asks for something and has no answer yet.
- A comment is from the review agent only if its body starts with `**dotnet:review` or `dotnet:review`. Everything else is from a person or another tool.

### 4c. Judge, fix, answer, resolve

For each open item decide one of:

- **Real issue:** fix it, whether Rules, Correctness or Lean. Nits are not fixed.
- **False positive:** the reviewer is wrong. Prove it with a concrete case from the code.
- **Intended:** a decision the reviewer did not know about (from the issue, the conversation, `CLAUDE.md`, the design doc or earlier PRs).

Don't accept a finding just because it was written down, and don't reject one just because it is extra work. A "To confirm by running" item: run what settles it, then treat it as a real issue or a false positive. If you can't tell whether something was intended, ask the user that one question and keep working on the rest.

Then, in this order:

1. Build and test as in step 3, commit (` - #<issue>`, saying the change answers the review, as the `commit` skill does), push. Normal commits, never a force-push, so comments stay on their lines.
2. Answer EVERY item on GitHub, in plain English:
   - fixed: `Fixed in <short sha>: <what changed>.`
   - false positive or intended: the reason in one or two sentences.

   Thread reply (body in a file):

   ```bash
   gh api graphql -f id='<thread id>' -F 'body=@<file>' -f query='mutation($id:ID!,$body:String!){addPullRequestReviewThreadReply(input:{pullRequestReviewThreadId:$id,body:$body}){comment{url}}}'
   ```

   A review body or plain PR comment can't be resolved, only answered: write the point and the answer to a file and run `gh pr comment <n> --body-file <file>`.
3. Resolve the thread:

   ```bash
   gh api graphql -f id='<thread id>' -f query='mutation($id:ID!){resolveReviewThread(input:{threadId:$id}){thread{isResolved}}}'
   ```

   One exception: a thread from a **person** that you rejected (false positive or intended) gets the answer but stays open, so they can answer back. Threads you fixed, and all review agent threads, get resolved.
4. Add every rejected finding to the decisions list.

### 4d. Again or done

- Done when the last round's review agent reported no blocking or Lean findings AND it ran `/code-review` (or every changed file is Markdown, or the user ruled it out) AND the only unresolved threads are people's threads you answered and left open.
- Otherwise add 1 to the round counter and go back to 4a. If the round skipped `/code-review`, tell the next agent so, and that it must run it.
- After round 3 with something still open, stop: tell the user what is left and ask whether to run more rounds. Three rounds, because the first finds most real problems and the second checks the fixes; later rounds mostly find new trims.

Before reporting, check the PR body still matches every commit on the branch (`git log --oneline origin/main..`) and correct it with `gh pr edit <pr> --body-file <file>` if not. Check its `Closes #<issue>` line too: if it says `Part of #<issue>` and the work has grown since, ask the user again (step 3).

## 5. Report

The PR link, the number of rounds, what was fixed, what was rejected and why, which people's threads are still open and waiting for an answer. The PR stays open for the user to merge; the next steps are `/close-session` before merging and `/sync-repo` after.
