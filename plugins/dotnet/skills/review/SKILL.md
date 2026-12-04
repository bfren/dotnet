---
name: review
description: Review a pull request in a bfren .NET repository against the bfren rules in rules.md (file headers, culture, tests, XML docs, Wrap, layout, shared files matching Wrap, commit and PR conventions), run /code-review for correctness, and on a yes post the findings as a PR comment that close-session can find. Use for "review the PR", "review this against the rules", "is this ready to merge", /dotnet:review [<pr>].
argument-hint: "[<pr>]"
---

# Review a PR against the bfren rules

The generic review skills look for bugs but don't know the rules in `rules.md`. This skill checks a PR against those rules, uses `/code-review` for correctness, and records that the review was done in a PR comment, which `close-session` looks for (step 1). Read the repository's `CLAUDE.md` first: where it differs from `rules.md`, it wins, and the behaviour it lists as intended is not a finding.

Running this skill is not a request to fix, commit, push or edit the PR (`rules.md` - "Before acting"). It reports findings and asks before posting them. Fixes for the PR belong in the PR's own session (`rules.md` - "One work item per session"): offer them, and make them only on a yes.

## 1. Find the PR and what it changes

With an argument, review that PR; otherwise the checked-out branch's PR. Name the PR in every command: without a number, `gh` uses whatever branch is checked out.

```bash
gh pr view <pr> --json number,url,state,headRefName,headRefOid,baseRefName,title,body,commits
git fetch
```

If the PR has merged or closed, say so and ask whether to review it anyway; don't post a comment on it.

**If the checkout is on the PR's branch:**

- **Uncommitted changes stop the review.** If `git status --porcelain` lists any, stop. List them, suggest a commit message for them, and carry on once they are committed. The message says what changed and why, starts with an -ing verb, and ends with ` - #<issue>` (`rules.md` - "Issues, branches and stacked PRs"). Don't commit them unless the user asks (`rules.md` - "Before acting"). A review has to name the commit it covers, and uncommitted work has none.
- **Unpushed commits are fine.** The review covers the local `HEAD` (`git rev-parse HEAD`), pushed or not. Read this PR's changes with `git diff origin/<base>...HEAD` (add `--name-only` for the list of files). The three dots limit the diff to this PR's commits, even when it stacks on another PR. If `git log --oneline origin/<branch>..` lists commits, say how many aren't pushed yet.

**If the checkout is on another branch**, another session may be working in it, so don't switch. The review covers `headRefOid`, the PR's head on GitHub: read the changes with `gh pr diff <pr>` (`--name-only` for the files), and read whole files with `git show <headRefOid>:<path>`.

"The reviewed commit" below means whichever of these the review covers.

**If the PR already has a review comment, this is a re-review.** Find the commit the latest one names:

```bash
gh pr view <pr> --json comments -q '[.comments[].body | select(startswith("<!-- dotnet:review "))] | last // "" | split(" ")[2] // ""'
```

If that commit is an ancestor of the reviewed commit, the re-review covers only the commits since it (`git diff <last reviewed>..<reviewed commit>`), looks only for blocking findings (step 3), and doesn't reopen anything the last review passed or raised. If it isn't an ancestor (the branch was rebased), review the whole PR again.

## 2. Check the rules

Go through each changed file against the matching sections of `rules.md`, reading enough of the surrounding code to judge it, not only the diff lines. Each finding names the file and line, the rule (its `rules.md` section or the `CLAUDE.md` line), and what to change.

- **File headers**: every C# file added under `src` or `apps` starts with the two-line header from `file_header_template` in that folder's `.editorconfig`.
- **EditorConfig**: tabs in `.cs` files, 2 spaces in XML, JSON, YAML and project files, LF line endings, no trailing whitespace outside Markdown.
- **Layout**: field, constant and property initialisers go on their own line after the `=`, indented one level.
- **Culture**: every `ToString`, `Convert.ToString`, `TryParse` and `string.Format` gets an explicit culture (`F.DefaultCulture` where Wrap is referenced, otherwise `CultureInfo.InvariantCulture`); no plain `$"…"` or `StringBuilder.Append(value)` for values that format by culture.
- **Wrap**: load the `wrap` skill and check any code that uses Wrap, tests included, against it.
- **XML docs**: load the `xml-docs` skill and check every `///` comment the PR adds or changes, and that new public members have one. The text must say what the code does.
- **Tests**: a bug fix comes with a test that reproduces it; a new or changed feature has its tests updated in the matching `Tests.<Project>`; test classes are `public`; `// Arrange`, `// Act`, `// Assert`, `Rnd`, NSubstitute and the `Wrap.*.Testing` helpers; `TestContext.Current.CancellationToken` passed where a method takes a token, `Arg.Any<CancellationToken>()` in `Received()` checks.
- **Embedded files**: no new `ResXFileRef` entries.
- **Style suppressions**: a new pragma or `NoWarn` covers a single real exception and says why.
- **Shared files**: a change to a file shared across the repositories (`.editorconfig` and the nested ones, `.gitignore`, `.gitattributes`, `global.json`, workflows, `Directory.*.props`, `dependabot.yml`) must match Wrap, the reference, line by line, with only project names changed (`../wrap` beside this checkout, or `gh api repos/bfren/wrap/contents/<path> -H "Accept: application/vnd.github.raw"`). Name any drift either way. For a changed workflow, also trace each way it can run (push, PR, Dependabot, fork, release, `workflow_dispatch`): say which secrets and permissions each gets and what breaks.
- **Commits**: each message says what changed and why, starts with an -ing verb and ends with ` - #<issue>`.
- **PR**: the branch is `<issue>-<slug>`; the body says what changed and why, which PR it stacks on (or that it is based on `main`), and `Closes #<issue>`; the base is the branch it was cut from. If the PR settles a `decision` issue, its commits write the outcome into `rules.md`, a skill, `CLAUDE.md` or a design doc (`rules.md` - "Issues, branches and stacked PRs").

If the PR changes C# and the checkout is on its branch, build and test as `rules.md` says ("Building and testing"), with `-warnaserror`, and report what fails. Otherwise say the build wasn't run and why.

## 3. Check correctness

If the PR changes no code (only Markdown, such as skills or `rules.md`), skip `/code-review`, on a first review as well as a re-review: read the diff yourself (on a re-review, only the new commits) for blocking problems, anything that would make a skill or rule do the wrong thing. Every `/code-review` run over prose finds wording to tighten, so its findings on text are nits and running it again after each fix never ends.

Otherwise, run `/code-review` for correctness bugs on the reviewed commit. On the PR's branch, give it the branch as the target (`/code-review <branch>`), so unpushed commits are included; otherwise give it the PR (`/code-review <pr>`). Pass on an effort level only if the user gave one, and never with `--comment` or `--fix`: this skill posts one comment of its own and fixes nothing unasked. Drop any finding that repeats a rules finding from step 2.

Check each of the rest yourself before sorting it: open the cited lines at the reviewed commit and any file the finding says is or isn't involved, and confirm the problem, its cause and the fix, not only the symptom. Where the files say otherwise, correct the cause, the fix or the severity, or drop the finding if the files show it is wrong. You're done checking when every item left names lines you have opened, and its cause and fix match what they say. Then sort each item:

- **A finding** when the diff, a file or a command shows the problem.
- **To confirm by running** when it is a guess about what will happen at run time that running the change would settle: "might prompt for permission", "might ignore `model:`", "might skip the check". Write down the run that settles each one (what to run and what to watch for). These are not findings: don't offer to fix them until a run shows the problem.

Mark each finding, from this step and step 2, **blocking** if it would make the code or skill do the wrong thing, otherwise **nit**.

## 4. Report, then ask before posting

Give the user the blocking findings in two groups, **Rules** and **Correctness**, each as `path:line` - the problem - the rule or reason - the fix. Put all the nits in one line after them, such as "3 nits (wording in `rules.md` and the README), not worth changing", with no locations or fixes. Then, in a separate group, **To confirm by running**, list the guesses from step 3, each as `path:line` - what might happen - the run that settles it. Say which checks found nothing, and which couldn't run (the build, a shared file with no copy in Wrap). In **Rules** and **Correctness**, only claim what the diff, a file or a command shows.

Then draft the PR comment and ask "shall I post this review on #<pr>?" Post it only on a yes:

```bash
gh pr comment <pr> --body-file <file>
```

The comment's first line is exactly `<!-- dotnet:review <reviewed commit> -->`, with the full 40-character SHA, so `close-session` can tell which commit was reviewed. The comment has the same groups as the report, **To confirm by running** included, so the PR's session can make those runs. Post it even when there are no findings ("No findings against `rules.md` or from `/code-review`."): the comment is the record that the review happened. Before posting, check that the reviewed commit is still the head: `git rev-parse HEAD` on the PR's branch, otherwise `gh pr view <pr> --json headRefOid`. If it has moved on, say so and ask whether to review the new commits first. If the reviewed commit isn't pushed yet, say that `close-session` only counts the review once it is pushed and becomes the PR's head.

Then offer to fix the blocking findings on the PR's branch, if this is the PR's session; otherwise list them as the brief for that session. Don't offer to fix nits: they get their one line, and a later review doesn't raise them again. With no blocking findings, say the next step is `/close-session` in the PR's session, not the merge: it records decisions and fixes the PR body while they can still land in the PR, and the PR is ready to merge once it has run. Commit fixes with a message ending `, from the review of #<pr> - #<issue>`, which `close-session` reads (step 1) to count the review without another one. Don't offer fixes for the **To confirm by running** group: list its runs for the user, and in the brief when there is one. A run of a changed skill tests the copy in the installed plugin, not the branch's, so say that it needs the branch's copy loaded.
