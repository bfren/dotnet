---
name: task-to-pr
description: Turn a task into a reviewed PR
when_to_use: Take one task in a bfren .NET repository from request to a reviewed PR - issue, branch, code and tests, commits, PR, then up to 3 review rounds, each by a fresh agent (Opus first, then Haiku on the fixes only) that posts inline comments, which get fixed, answered and resolved. Accepts an issue number or URL, plain text, the task discussed in the chat, or a PR link to continue an open PR. Commits, pushes and posts on GitHub, so it runs only when the user types /dotnet:task-to-pr, never on Claude's own initiative.
argument-hint: "[<issue> | <pr url> | <task>]"
disable-model-invocation: true
---

# Turn a task into a reviewed PR

Take one task from request to a clean, reviewed PR, and leave the PR open: this skill never merges it. Read the repository's `CLAUDE.md` first: where it differs from `rules.md`, it wins, and the behaviour it lists as intended is not a finding.

The request: $ARGUMENTS

## What running this skill allows

The user typing `/dotnet:task-to-pr` is their explicit request, for this task only, to do what `rules.md` ("Before acting") otherwise leaves to them:

- write and change code in `src` and `apps`, not only tests and benchmarks;
- commit every file this task changes, `src` and `apps` included, with Claude as the author;
- push the task's branch, open its PR and edit its body;
- post reviews on the PR, reply to its comments and resolve its threads;
- run the review rounds of step 4 without stating their cost first: it is the same every run (bfren/dotnet#132).

Everything else in `rules.md` still holds: never merge, tag or publish, never force-push or push to `main`, stage only files this task changed (no `git add -A`), and ask before deleting files or branches, resetting history or changing CI workflows.

## 1. Get the task

- **A link to an open PR:** continue that PR and open no new one. The task is what is still open on it: read it with `gh pr view <n> --json title,body,comments,reviews`, and the issue it closes or is part of as below. In step 2, switch to the PR's branch; create no branch. Skip step 3. In step 4, fill the decisions list from findings already rejected on the PR, start the round counter at 1, as for a new PR, do 4b and 4c first, then go on with 4a.
- **An issue number or URL:** `gh issue view <n> --json title,body,comments`. Not `--comments`: it leaves out the body. An issue in another repository's tracker that you have no tool for: ask the user to paste it. Never guess what an issue says.
- **Plain text, or no argument:** the task is that text plus what the conversation discussed. Find or create its issue as `rules.md` says ("Issues, branches and PRs").

Restate the task in one or two sentences and give the plan in plain words. Don't list what running this skill allows, or give the cost of the review rounds: the user knows both (bfren/dotnet#132). Wait for the user's go, then carry out the plan. Ask before widening its scope.

## 2. Branch

Work in the current checkout, following `rules.md` ("Issues, branches and PRs"), not a worktree: the other skills and `/sync-repo` all work on the checkout, and one task runs at a time.

- Already on the task's branch (for a PR being continued, its `headRefName`): stay on it.
- Otherwise, if `git status --porcelain` shows uncommitted changes, ask before switching: they would move with you. Then cut the branch: `git switch main`, `git pull`, `git switch -c <issue>-<slug>`. For a PR being continued: `git fetch`, then `git switch <headRefName>`.
- If the checked-out branch has an open PR for other work, don't switch yet: ask the user which of the `rules.md` options they want.
- Other sessions may share this checkout and switch its branch. Before every commit and push, check `git branch --show-current` is still the task's branch; if not, stop and tell the user.

## 3. Implement and open the PR

- Implement the task, following `rules.md`: a bug fix starts with a failing test, a feature gets its tests, `///` comments through the `xml-docs` skill, Wrap code through the `wrap` skill.
- Build with `-warnaserror` and run the tests as `rules.md` says ("Building and testing"). Gate on the exit codes, and fix everything they report.
- Commit in the batches the `commit` skill describes (code, then tests, then docs), each message in the `rules.md` form ending with ` - #<issue>`, staging files by name. Make every commit, here and in step 4, with `git commit --author='Claude <noreply@anthropic.com>'`: without it, git makes the user the author. Then push with `git push -u origin HEAD`. If a commit or push fails, stop and tell the user: a locked signing key needs them at the computer, and signing is never turned off to get past it.
- Write the body to a file in the scratchpad and open the PR with `gh pr create --base main --head <branch> --title "<title>" --body-file <file>`. The body is as `rules.md` says ("Issues, branches and PRs"), and also says how it was tested.
- Never leave `Closes #<issue>` out on your own judgement. If the PR won't finish the issue, say what is left and ask the user before opening it: keep `Closes` and move what is left to a new issue, or write `Part of #<issue>` instead.

## 4. Review loop

Keep a round counter, starting at 1, the full SHA of the commit each round reviewed (none if its verdict was `incomplete`), and a list of **decisions**: findings you rejected, each with the reason.

### 4a. Review with a fresh agent

The `dotnet:review` skill decides what is checked, what may be skipped and how findings are written. This skill runs `/code-review` and judges its findings itself, while an agent checks the rules and Lean and posts its report on the PR.

First set what the round covers:

- **Round 1:** the whole PR.
- **Later rounds:** only what changed since the last reviewed commit, `<last sha>..<head sha>`. If no round has finished a review, or `git merge-base --is-ancestor <last sha> HEAD` fails (the branch was rebased), or `git log --merges --oneline <last sha>..HEAD` lists anything (`main` was merged in, so the range holds other PRs' changes), the round covers the whole PR again.

Run `/code-review` yourself, never leave it to the review agent: Sonnet agents skipped it on 17 of 26 reviews of code PRs, whatever the skill said (bfren/dotnet#112). Each round, list the changed files it covers that aren't Markdown:

```bash
# the whole PR
gh pr diff <n> --name-only --exclude '*.md'
# only what changed since the last round
git diff --name-only <last sha>..<head sha> -- ':!*.md'
```

- **It lists any file:** `<state>` is `running in the main session`. Start `/code-review medium <branch>` for the whole PR, or `/code-review medium <last sha>..<head sha>` for only what changed (another level only if the user gave one), and the review agent below in the SAME turn, as two tool calls in one message. Neither needs the other's result, and each turn spent launching or waiting re-reads the whole session (bfren/dotnet#136). Then wait for both. Fix nothing until both have answered.
- **It lists nothing:** `<state>` is `not needed, every changed file this round covers is Markdown`. Start only the agent.
- **The user ruled `/code-review` out:** `<state>` is `ruled out by the user`. Start only the agent.

The agent is a NEW agent, started with the Agent tool: `subagent_type: "general-purpose"`, never a fork, which would ignore the model and effort and not review with fresh eyes. Set both from the round counter (bfren/dotnet#118):

- **Round 1:** `model: "opus"`, `effort: "low"`. Nothing later catches a rule, XML doc or Lean problem this round misses.
- **Later rounds:** `model: "haiku"`, `effort: "high"`.

Wait for its answer. If the Agent tool is not available, run `dotnet:review` yourself and say in the report that the review was not independent.

Its prompt. Fill in the placeholders and add nothing else, unless the user set a limit for this task. `<scope>` is one of:

- the whole PR: `Review the whole PR.`
- only what changed: `Commit <last sha> is already reviewed. Review as step 1 of the skill says for a branch this session already reviewed: only what changed since that commit (git diff <last sha>..<head sha>), only blocking findings, and nothing the last round passed or raised. Read the PR's earlier reviews and threads to see what was raised.`

> Review PR `<url>`. The code is checked out at `<repository path>`, on the PR's branch; work there. This is review round `<N>`. Change no code, and commit or push nothing. The user approved posting this review on the PR.
> 1. Load the `dotnet:review` skill with the Skill tool and follow all of it for PR `<n>`, except that its step 4 report is posted on the PR as below, and offers no fixes. Read the issue the PR closes or is part of with `gh issue view <issue> --json title,body,comments`. Behaviour it asks for is not a finding. `<scope>`
> 2. The caller handles `/code-review` for commit `<short sha>`: `<state>`. Do as step 3 of the skill says for that, and never run `/code-review` yourself. If no state is given here, or the PR's head is another commit, the verdict is `incomplete`.
> 3. These decisions are already made. Do not report them again unless you have a new concrete case: `<decisions list, or "none">`.
> 4. Post the report as ONE GitHub review with event `COMMENT`, as the JSON `{"event":"COMMENT","body":"...","comments":[{"path":"...","line":N,"side":"RIGHT","body":"..."}]}`. Each blocking or Lean finding is one inline comment, on the line it is about (`start_line` plus `line` for a range). It starts with `**dotnet:review (round <N>): <Rules|Correctness|Lean> <number>**`, then gives the finding as step 4 sets it out. The rest of the report goes in the review body. The body's first line is `dotnet:review (round <N>)`. The second is `Automated review by a Claude agent, posted from the user's account. PR #<n>, commit <short sha>.`, with the commit you reviewed. The verdict line ends it.
> 5. GitHub rejects the whole review if one comment sits on a line that is not part of the PR diff. Check each line against `gh pr diff <n>`. A finding outside the diff goes on the nearest changed line it belongs to, or into the review body.
> 6. No blocking or Lean findings: post the report all the same, with `dotnet:review (round <N>): no findings.` as its first line.
> 7. Post the review with three separate commands, never joined into one:
>    - write the JSON to `review-pr<n>-round<N>.json` in your scratchpad;
>    - read the file back, and check that its first two lines name round `<N>`, PR `<n>` and the PR's head commit (`gh pr view <n> --json headRefOid`). If not, don't post it: put it right and check again;
>    - run `gh api repos/{owner}/{repo}/pulls/<n>/reviews --input <file>`.
> 8. If permission for any of these commands is refused, stop: don't try again or post it another way. Answer with the exact refusal and the whole review, with the path and line of each comment. Give the review you wrote, never one read from a file: other agents share the scratchpad, so a file there may hold another PR's review.
> 9. Otherwise, answer with the number of findings in each group, the review URL, and the verdict line.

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

Then add every finding from this round's `/code-review`, if it ran. The agent never saw them, so nothing else catches a real bug among them: each one is an open item.

### 4c. Judge, fix, answer, resolve

Before judging a finding, check it against the spec: the issue and the plan the user approved. If fixing it would add to, change or contradict the spec, don't fix or reject it. Ask the user, and keep working on the rest. Their answer makes it a real issue or intended. Until then, leave its thread open and don't start another round (bfren/dotnet#116).

For each other open item decide one of:

- **Real issue:** fix it, whether Rules, Correctness or Lean. Nits are not fixed.
- **False positive:** the reviewer is wrong. Prove it with a concrete case from the code.
- **Intended:** a decision the reviewer did not know about (from the conversation, `CLAUDE.md`, the design doc or earlier PRs), or the user's answer to a clash with the spec.

Don't accept a finding just because it was written down, and don't reject one just because it is extra work. A "To confirm by running" item: run what settles it, then treat it as a real issue or a false positive. If you can't tell whether something was intended, ask the user that one question and keep working on the rest.

Nobody has checked a `/code-review` finding yet, so check it before deciding: open the lines it cites and any file it says is or isn't involved, and confirm the problem, its cause and the fix with a concrete case (this input leads to this wrong result). Drop one that repeats a finding of the agent's. A guess about what happens at run time is a "To confirm by running" item. A bug that was there before the branch isn't fixed here: list it in the report as a possible new issue.

Then, in this order:

1. Build and test as in step 3, commit (` - #<issue>`, saying the change answers the review, as the `commit` skill does), push. Normal commits, never a force-push, so comments stay on their lines. Before going on to 2 and 3, or editing the PR body, run `git rev-parse HEAD` and `gh pr view <n> --json headRefOid` as commands of their own. Both must give the same SHA, and not the one this round reviewed: after a failed commit they still match, on the old commit, and the PR would be told about a fix that isn't there (bfren/dotnet#144). If only GitHub's is old, wait a few seconds and look once more. If it is still wrong, stop as step 3 says.
2. Answer EVERY item on GitHub, except those waiting for the user's answer, in plain English. A `/code-review` finding has no thread to answer: if you fixed it, say so in a PR comment; if you rejected it, only add it to the decisions list.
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

- Done when the last round's verdict is `ready for /close-session`, with no Lean findings, AND every `/code-review` finding of that round was checked and none led to a fix, AND the only unresolved threads are people's threads you answered and left open.
- Otherwise add 1 to the round counter and go back to 4a.
- After round 3 with something still open, stop: tell the user what is left and ask whether to run more rounds. Three rounds, because the first finds most real problems and the second checks the fixes; later rounds mostly find new trims.

Before reporting, check the PR body still matches every commit on the branch (`git log --oneline origin/main..`) and correct it with `gh pr edit <pr> --body-file <file>` if not. Check its `Closes #<issue>` line too: if it says `Part of #<issue>` and the work has grown since, ask the user again (step 3).

## 5. Report

The PR link, the number of rounds, what was fixed, what was rejected and why, which people's threads are still open and waiting for an answer. The PR stays open; the next step is `/close-session`, which asks before merging and then runs `/sync-repo`.
