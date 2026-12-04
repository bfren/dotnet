# bfren .NET conventions

These rules come from the `dotnet` plugin in bfren/dotnet and hold in every bfren .NET repository. The repository's own `CLAUDE.md` adds its specifics (project overview, target frameworks, intended behaviour) and wins where it differs.

## Building and testing

```bash
dotnet restore <solution>.slnx
# -warnaserror fails on any warning, as CI does
dotnet build <solution>.slnx --no-restore --configuration Debug -warnaserror
# Microsoft.Testing.Platform (set in global.json) needs --solution
dotnet test --solution <solution>.slnx --no-restore --no-build --configuration Debug
```

These match the shared `test.yml` workflow in bfren/dotnet. The solution leaves the test projects and apps out of Release builds (`<Build Solution="Release|*" Project="false" />` in the `.slnx`, so on every platform), so build and test in Debug. Before handing back C# changes, build with `-warnaserror` and run the tests, and fix everything they report.

## EditorConfig

- **Indent**: tabs (size 4) in `.cs` files, 2 spaces in XML/JSON/YAML and project files (`*.csproj`, `*.props`, `*.slnx`), 4 spaces elsewhere.
- **Line endings**: LF (`.editorconfig` and `.gitattributes`), so files written by tools that save LF need no conversion. Don't convert files to CRLF.
- **Charset**: UTF-8.
- **Trailing whitespace**: trimmed in every file type except Markdown, where two trailing spaces are a line break.
- **File header**: every C# file in `src` and `apps` starts with the repository's two-line header, e.g. `// Wrap: Functional Monads for .NET` / `// Copyright (c) bfren - licensed under https://mit.bfren.dev/2019`. The template is `file_header_template` in the `.editorconfig` in `src`, `tests` and `apps`; IDE0073 is an error in `src` and `apps`, so a missing or wrong header fails every build there.

`.editorconfig` only holds settings that differ from the .NET defaults (`dotnet new editorconfig`).

## Style checking

The build is the only style gate, so CI calls the shared `test.yml` with `style: false`. `EnforceCodeStyleInBuild` is on, so the IDE rules below are reported by the build. `AnalysisLevel` is pinned (e.g. `11.0-recommended`) so a newer SDK can't add rules that fail CI, and `TreatWarningsAsErrors` is on when `CI=true`, so any warning fails CI while a local build only shows it. The exception is NU1901 (a low-severity vulnerability), which stays a warning: moderate and above fail. Run `dotnet build -warnaserror` to see exactly what CI will reject.

Only a few rules are warnings: IDE0005 (unnecessary `using`), IDE0055 (formatting), IDE0060 (unused parameter), IDE1006 (naming), the CA rules in the pinned analysis level, and the compiler, nullability and XML doc warnings. Every other style preference is a suggestion: it shows in the editor and never fails anything. Use `dotnet format style` to apply fixes, not as a check. Add a pragma only for a single real exception.

## Layout

Put a field, constant or property initialiser on its own line after the `=`, indented one level, just as `=>` bodies are:

```csharp
internal const LogLevel DefaultFailureLevel =
	LogLevel.Warning;
```

A field with no initialiser stays on one line.

## Wrap

Load the `wrap` skill before writing, changing or reviewing code that uses Wrap, tests included.

## Culture

Format and parse every value with an explicit culture, never the current one: pass it to `ToString`, `Convert.ToString`, `TryParse` and `string.Format`. Use `F.DefaultCulture` in code that references Wrap, otherwise `CultureInfo.InvariantCulture`. For string interpolation use `string.Create(culture, $"…")`, and with a `StringBuilder` append `Convert.ToString(value, culture)`, because plain `$"…"` and `Append(value)` use the current culture. Output must look the same on every server.

## Embedded files

Don't embed files in a `.resx` as `ResXFileRef` entries: C# Dev Kit on macOS empties `Resources.Designer.cs` for them, even with forward-slash paths (bfren/rnd#291). Add the file to the project with `<EmbeddedResource Include="…" LogicalName="…" />` and read it with `Assembly.GetManifestResourceStream("<LogicalName>")`.

## XML doc comments

`GenerateDocumentationFile` is on and the comments become the NuGet IntelliSense text, so they must be accurate. Use the `xml-docs` skill whenever you write or correct `///` comments. The repository's `CLAUDE.md` lists behaviour that is intended and must be documented, not reported.

## Tests

- To fix a bug, first add a test that reproduces it and fails, then make it pass.
- When adding or changing a feature, add or update its tests in the matching test project.
- xUnit v3 on Microsoft.Testing.Platform. One test project per `src` project, named `Tests.<Project>`, which can see that project's internals.
- Test classes must be `public`, including the outer class of nested test classes: xUnit silently skips an `internal` class.
- Use `// Arrange`, `// Act`, `// Assert`, `Rnd` for random values, NSubstitute for substitutes, and the `Wrap.*.Testing` helpers for Wrap values.
- Pass `TestContext.Current.CancellationToken` where a method takes a token (xUnit1051). In an NSubstitute check (`Received()`), pass `Arg.Any<CancellationToken>()` instead, so the check matches whatever token the code sent. Don't turn xUnit1051 off.

## Issues, branches and stacked PRs

Every piece of work has a GitHub issue, a branch and a PR, and PRs stack. Before changing any files:

1. **Issue:** look for an open issue that covers the work (`gh issue list --search "<words>"`). If there isn't one, create it with a short title and a body that says what and why.
2. **Stack:** list the open PRs (`gh pr list --state open --json number,headRefName,baseRefName`). The top of the stack is the open PR whose branch is not the base of any other open PR. If there are no open PRs, the base is `main`. If there is more than one top, ask which to build on.
3. **Branch:** if a branch for the issue already exists, work on it. Otherwise cut `<issue>-<slug>` (e.g. `183-remove-either`, with no `#`, which shells and URLs treat specially) from the top of the stack with `gh issue develop <issue> --name <issue>-<slug> --base <top-of-stack> --checkout`, which creates the branch on GitHub already linked to the issue and switches the checkout to it. Don't cut the branch with `git` alone: GitHub only reads `Closes #<issue>` when the PR's base is `main`, so a stacked PR on an unlinked branch has no link to its issue until it is retargeted. The linked branch shows in the issue's Development panel; the PR's own Development sidebar still shows no issue until its base is `main`.
4. **PR:** open it with `--base` set to the branch you cut from, and say in the body which PR it stacks on. Write `Closes #<issue>` in the body as well: it closes the issue once the change reaches `main`.

Commit messages say what changed and why, start with an -ing verb, and end with ` - #<issue>`, e.g. `Removing the obsolete names - #182`.

When a PR lower in the stack changes (a rebase, a fix after review), rebase the branches above it onto the new tip, top-down, and push with `--force-with-lease`. Ask "shall I switch to `<branch>`?" before switching to each branch above it. When a lower PR merges and its branch is deleted, GitHub moves the next PR's base to that PR's base.

**Decisions** are GitHub issues while they are open, not notes in `.md` files, so `gh search issues --owner bfren --label decision --state open` lists every one. Open a decision as an issue labelled `decision` in the repository whose files it would change; one that affects every repository goes in bfren/dotnet. Follow-up work in other repositories gets its own issues that link back to it. The commit that settles it writes the outcome, with a short why and a link to the issue, into `rules.md` or a skill (shared) or the repository's `CLAUDE.md` or design doc (one repository). A design doc keeps at most a one-line `Open: #<issue>` pointer to a decision that is still open.

Each part of a decision has one home (#38):

- **The issue holds the question and its answer:** the question, the options and sketches, the discussion, then a closing comment `Decided: <outcome>, because <why>`. The PR that records it says `Closes #<issue>`.
- **The PR holds the evidence for the change:** what changed, the tests that pin it, and any measurements.
- **The doc holds the current outcome:** one short entry per decision (the outcome, a sentence or two of why, the tests, the issue link), and at most the one-line `Open: #<issue>` pointer while it is open. Don't repeat the reasoning or evidence there.

The answer goes on the issue rather than the PR because some decisions change no code and have no PR, one PR can settle several decisions and one decision can take several PRs, and PR bodies get rewritten as stacks are rebased while closed issue comments stay put. `gh search issues --owner bfren --label decision --state closed reason:completed` then lists every settled decision with its outcome.

## One work item per session

Each issue is worked in its own Claude Code session, so no session's context window fills up with earlier work.

- When asked for work that needs a new issue, and this session has already worked on a different issue, don't do it here. Start a new session for it (in the Claude desktop app, start one with a brief; elsewhere, give the user the brief to paste into a new session). The brief names the repository, the issue (or what it should say), the branch to cut from, and what done looks like, so the new session doesn't need this one's history.
- Stay in this session for anything about its own issue or PR: review fixes, rebases, CI failures, questions.
- Each session works on its issue's branch in the repository's own checkout, not in a git worktree. Sessions share that checkout, so only one session at a time changes a repository's files. Once its PR merges, the second run of `close-session` asks before switching to `main` and deleting the local branch.
- Questions that change nothing (explaining code, checking a PR's state) don't need a new session.
- Review a PR against these rules with the `review` skill (`/dotnet:review`): it checks the diff against this file, runs `/code-review` for correctness, and on a yes posts its findings as a PR comment marked with the commit it reviewed. Run it before closing the session, so its fixes land in the PR.
- Close a session in two runs of the `close-session` skill (`/close-session`). The first is before the PR merges: it checks the PR, asks whether to review it first if no review covers its latest commit, records decisions and lessons, and completes the PR body, so all of that lands in the PR. The second is after the merge: it switches back to `main` and deletes the branch (`/sync-repo` does this too). So once a PR is ready, the next step is `/close-session`, not the merge; suggest merging only after it has run.

## Before acting

Prepare releases with the `prep-release` skill (`/prep-release`). Only the user publishes a release: never tag, publish or merge a prep PR.

Commit, push, open a PR or edit a PR's body only when the user asks: the steps above say how work is organised, not that it is done unprompted. Stage only the files you changed, never the user's own edits, so `git add -A` is out.

Ask first before deleting files or branches, resetting history, force-pushing (except rebasing stacked branches as above), changing CI workflows, or pushing to `main`.
