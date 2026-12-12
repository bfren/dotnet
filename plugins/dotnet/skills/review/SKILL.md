---
name: review
description: Review a branch against the bfren rules
when_to_use: Review a branch or pull request in a bfren .NET repository against the bfren rules in rules.md (culture, tests, XML docs, Wrap, layout, shared files matching Wrap, commit and PR conventions) and run /code-review for correctness, uncommitted changes included. A gate the user runs when they choose, mid-work or before merging. Use for "review the PR", "review this against the rules", "is this ready to merge", /dotnet:review [<pr>].
argument-hint: "[<pr>]"
---

# Review a branch against the bfren rules

The generic review skills look for bugs but don't know the rules in `rules.md`. This skill checks a branch against those rules and uses `/code-review` for correctness. The user runs it when they choose, mid-work or before merging; nothing else requires it. Read the repository's `CLAUDE.md` first: where it differs from `rules.md`, it wins, and the behaviour it lists as intended is not a finding.

Running this skill is not a request to fix, commit, push or edit the PR (`rules.md` - "Before acting"). It reports findings and offers fixes.

## 1. Find what to review

With an argument, review that PR; otherwise the checked-out branch and its PR, if it has one. Name the PR in every command: without a number, `gh` uses whatever branch is checked out.

```bash
gh pr view <pr> --json number,url,state,headRefName,headRefOid,baseRefName,title,body,commits
git fetch
```

If the PR has merged or closed, say so and ask whether to review it anyway.

**If the checkout is on the branch**, review it as it is on disk, uncommitted changes included: the user writes the code in `src` and `apps` and commits it themselves, so it is often not committed yet. The base is the PR's `baseRefName`. With no PR yet, it is `main`, unless the branch wasn't cut from `main` (the user may have stacked it by hand): then ask which branch it was cut from, or the diff would include that branch's changes too. Read the changes with `git diff origin/<base>...HEAD` (the committed ones) and `git diff HEAD` (the uncommitted ones); add `--name-only` for the list of files.

**If the checkout is on another branch**, another session may be working in it, so don't switch. Review `headRefOid`, the PR's head on GitHub: read the changes with `gh pr diff <pr>` (`--name-only` for the files), and read whole files with `git show <headRefOid>:<path>`.

**If this session already reviewed the branch**, review only what changed since that review (the commit its report named, plus any uncommitted changes), look only for blocking findings (step 3), and don't reopen anything the last review passed or raised. If the branch was rebased since, review it all again.

## 2. Check the rules

The build enforces formatting and file headers, so leave those to it. Go through each changed file against the matching sections of `rules.md`, reading enough of the surrounding code to judge it, not only the diff lines. Each finding names the file and line, the rule (its `rules.md` section or the `CLAUDE.md` line), and what to change.

- **Layout**: field, constant and property initialisers go on their own line after the `=`, indented one level.
- **Culture**: every `ToString`, `Convert.ToString`, `TryParse` and `string.Format` gets an explicit culture (where Wrap is referenced, `F.DisplayCulture` for text people read or type and `CultureInfo.InvariantCulture` for values a machine reads back, such as IDs, URLs and database text; otherwise `CultureInfo.InvariantCulture`); no plain `$"…"` or `StringBuilder.Append(value)` for values that format by culture.
- **Wrap**: load the `wrap` skill and check any code that uses Wrap, tests included, against it.
- **XML docs**: load the `xml-docs` skill and check every `///` comment the branch adds or changes, and that new public members have one. The text must say what the code does.
- **Tests**: a bug fix comes with a test that reproduces it; a new or changed feature has its tests updated in the matching `Tests.<Project>`; test classes are `public`; `// Arrange`, `// Act`, `// Assert`, `Rnd`, NSubstitute and the `Wrap.*.Testing` helpers; `TestContext.Current.CancellationToken` passed where a method takes a token, `Arg.Any<CancellationToken>()` in `Received()` checks.
- **Embedded files**: no new `ResXFileRef` entries.
- **Style suppressions**: a new pragma or `NoWarn` covers a single real exception and says why.
- **Shared files**: a change to a file shared across the repositories (`.editorconfig` and the nested ones, `.gitignore`, `.gitattributes`, `global.json`, workflows, `Directory.*.props`, `dependabot.yml`) must match Wrap, the reference, line by line, with only project names changed (`../wrap` beside this checkout, or `gh api repos/bfren/wrap/contents/<path> -H "Accept: application/vnd.github.raw"`). Name any drift either way. For a changed workflow, also trace each way it can run (push, PR, Dependabot, fork, release, `workflow_dispatch`): say which secrets and permissions each gets and what breaks.
- **Commits**: each message says what changed and why, starts with an -ing verb and ends with ` - #<issue>`.
- **PR**, if there is one: the body says what changed and why, and has `Closes #<issue>` for every issue it finishes.

If the branch changes C# and the checkout is on it, build and test as `rules.md` says ("Building and testing"), with `-warnaserror`, and report what fails. Otherwise say the build wasn't run and why.

## 3. Check correctness

If the branch changes no code (only Markdown, such as skills or `rules.md`), skip `/code-review`: read the diff yourself for blocking problems, anything that would make a skill or rule do the wrong thing. Every `/code-review` run over prose finds wording to tighten, so its findings on text are nits and running it again after each fix never ends.

Otherwise, run `/code-review` for correctness bugs. On the branch, give it the branch as the target (`/code-review <branch>`), and if there are uncommitted changes, also run it with no target, which reviews the uncommitted diff. On another branch, give it the PR (`/code-review <pr>`). Pass on an effort level only if the user gave one, and never with `--comment` or `--fix`: this skill fixes nothing unasked. Drop any finding that repeats a rules finding from step 2.

Check each of the rest yourself before sorting it: open the cited lines and any file the finding says is or isn't involved, and confirm the problem, its cause and the fix, not only the symptom. Where the files say otherwise, correct the cause, the fix or the severity, or drop the finding if the files show it is wrong. Then sort each item:

- **A finding** when the diff, a file or a command shows the problem.
- **To confirm by running** when it is a guess about what will happen at run time that running the change would settle: "might prompt for permission", "might ignore `model:`", "might skip the check". Write down the run that settles each one (what to run and what to watch for). These are not findings: don't offer to fix them until a run shows the problem.

Mark each finding, from this step and step 2, **blocking** if it would make the code or skill do the wrong thing, otherwise **nit**.

## 4. Report

Start with what was reviewed: the branch, the commit (`git rev-parse HEAD`, or `headRefOid`), and whether uncommitted changes were included, so a later review in this session can cover only what came after.

Then give the blocking findings in two groups, **Rules** and **Correctness**, each as `path:line` - the problem - the rule or reason - the fix. Put all the nits in one line after them, such as "3 nits (wording in `rules.md` and the README), not worth changing", with no locations or fixes. Then, in a separate group, **To confirm by running**, list the guesses from step 3, each as `path:line` - what might happen - the run that settles it. Say which checks found nothing, and which couldn't run (the build, a shared file with no copy in Wrap). In **Rules** and **Correctness**, only claim what the diff, a file or a command shows.

Then offer to fix the blocking findings. Tests and benchmarks Claude can fix on a yes. Code in `src` and `apps` is the user's: for each finding there, show the current code and its replacement for the user to make, unless they say Claude may change it. Don't offer to fix nits: they get their one line, and a later review doesn't raise them again. Don't offer fixes for the **To confirm by running** group: list its runs. A run of a changed skill tests the copy in the installed plugin, not the branch's, so say that it needs the branch's copy loaded (`claude --plugin-dir`).

With no blocking findings, say the next step is `/close-session` before merging.
