# bfren .NET conventions

These rules hold in every bfren .NET repository. The repository's own `CLAUDE.md` adds its specifics and wins where it differs.

## Building and testing

```bash
dotnet restore <solution>.slnx
dotnet build <solution>.slnx --no-restore --configuration Debug -warnaserror
# Microsoft.Testing.Platform (set in global.json) needs --solution
dotnet test --solution <solution>.slnx --no-restore --no-build --configuration Debug
```

These match the shared `test.yml` workflow in bfren/dotnet. The `.slnx` leaves the test projects and apps out of Release builds, so build and test in Debug. Before handing back C# changes, build with `-warnaserror` and run the tests, and fix everything they report.

## EditorConfig

Follow `.editorconfig`: tabs in `.cs` files, 2 spaces in XML, JSON, YAML and project files, LF line endings (don't convert to CRLF), UTF-8. The build reports C# formatting (IDE0055) and the file header (IDE0073, an error in `src` and `apps`).

## Style checking

The build is the only style gate (`EnforceCodeStyleInBuild` is on), so CI calls the shared `test.yml` with `style: false`. `AnalysisLevel` is pinned (e.g. `11.0-recommended`) so a newer SDK can't add rules that fail CI. Any warning fails CI, while a local build only shows it, except NU1901 (a low-severity vulnerability), which stays a warning.

Only a few rules are warnings: IDE0005 (unnecessary `using`), IDE0055 (formatting), IDE0060 (unused parameter), IDE1006 (naming), the CA rules in the pinned analysis level, and the compiler, nullability and XML doc warnings. Every other style preference is a suggestion and never fails anything. Use `dotnet format style` to apply fixes, not as a check. Add a pragma only for a single real exception.

## Layout

Keep C# lines to 120 characters (a tab is 4), comments included, unless splitting a URL, string or `cref` reads worse. Don't rewrap lines you aren't changing.

Put a field, constant or property initialiser on its own line after the `=`, indented one level, just as `=>` bodies are:

```csharp
internal const LogLevel DefaultFailureLevel =
	LogLevel.Warning;
```

A field with no initialiser stays on one line.

## Wrap

Load the `wrap` skill before writing, changing or reviewing code that uses Wrap, tests included. For values that can fail or be missing, use Wrap, not `Result<T, E>`, `Option<T>` or another functional library.

## Functional C#

- Model data as records. Model variants as `closed` record hierarchies or `union` types, and use switch expressions over them.
- Return a `Failure` for errors at request time and from domain logic. Configuration errors throw at startup. Throw elsewhere only where the API says so (`Unwrap`, `Expect`).
- `bool` is fine for predicates and the `TryX` pattern. Return a union when the caller has to act on more than one reason.
- Don't add a discard arm (`_ =>`) to a `switch` over a union, unless an analyser (IDE0010) or a measured cost needs one. Say which in a comment.
- Fewer allocations beat neater syntax. LINQ is fine off the hot path; on a hot path, measure, and use a loop if LINQ costs more.
- Use `ImmutableArray<T>` or frozen collections for fixed data. Give an `ImmutableArray<T>` out as itself, not as `IEnumerable<T>` or `IReadOnlyList<T>`, which allocates.
- A mutable builder is fine when it is locked before use (Merlin's `Router`).
- Choose struct or class for each type by measuring, and give the reason in a comment on the type.
- Extensions: classic `this` methods in partial static classes, one method per file. Use extension blocks only for extension properties, static members or operators.
- When a property needs logic in an accessor (validating, normalising, lazy setup), use the `field` keyword, not a private backing field: `get => field ?? http.User;` (Merlin's `Req.User`). Keep a named field only when another member must read or write it past the accessor's logic, or when it is not one property's backing store, and say why in a comment beside it (Wrap's `Monad`).
- Avoid the null-forgiving `!` and nullable types (`T?`) unless absolutely necessary: `!` hides a missing value from the compiler, so the code can throw at runtime. Handle a value that may be missing with a `switch` that has a fallback, or with `Maybe<T>`.

## Culture

Format and parse every value with an explicit culture, never the current one: pass it to `ToString`, `Convert.ToString`, `TryParse` and `string.Format`. Use `F.DisplayCulture` for text people read or type, and `CultureInfo.InvariantCulture` for values a machine reads back (IDs, URLs, database text). For string interpolation use `string.Create(culture, $"…")`, and with a `StringBuilder` append `Convert.ToString(value, culture)`: plain `$"…"` and `Append(value)` use the current culture.

## Embedded files

Don't embed files in a `.resx` as `ResXFileRef` entries: C# Dev Kit on macOS empties `Resources.Designer.cs` for them, even with forward-slash paths (bfren/rnd#291). Add the file to the project with `<EmbeddedResource Include="…" LogicalName="…" />` and read it with `Assembly.GetManifestResourceStream("<LogicalName>")`.

## XML doc comments

The comments become the NuGet IntelliSense text, so they must be accurate. Use the `xml-docs` skill whenever you write or correct `///` comments.

## Tests

- To fix a bug, first add a test that reproduces it and fails, then make it pass.
- When adding or changing a feature, add or update its tests in the matching test project.
- xUnit v3 on Microsoft.Testing.Platform. One test project per `src` project, named `Tests.<Project>`, which can see that project's internals.
- Test classes must be `public`, including the outer class of nested test classes: xUnit silently skips an `internal` class.
- Use `// Arrange`, `// Act`, `// Assert`, `Rnd` for random values, NSubstitute for substitutes, and the `Wrap.*.Testing` helpers for Wrap values.
- Pass `TestContext.Current.CancellationToken` where a method takes a token (xUnit1051). In an NSubstitute check (`Received()`), pass `Arg.Any<CancellationToken>()` instead. Don't turn xUnit1051 off.

## Issues, branches and PRs

Every piece of work starts with a GitHub issue. Before changing any files:

1. **Issue:** look for an open issue that covers the work (`gh issue list --search "<words>"`). If there isn't one, create it with a short title and a body that says the problem, why it matters and any proposed solutions.
2. **Branch:** if the user is already on a branch for the work, stay on it. Otherwise cut `<issue>-<slug>` from `main` (`git switch main`, `git pull`, `git switch -c <issue>-<slug>`), e.g. `183-remove-either`, with no `#`. If there are uncommitted changes, ask before switching. Other issues can be part of the same branch's work.
3. **PR:** open it into the branch it was cut from. The body says what changed and why, and has `Closes #<issue>` for every issue it finishes.

Claude doesn't stack branches. If the checked-out branch has an open PR and isn't for this work, don't switch or cut a branch yet: say which branch and PR they're on, and ask which they want:

- cut the new branch from `main` and leave the PR open;
- finish the PR first: `/close-session`, then cut the new branch from `main`;
- or the user stacks a branch and PR themselves.

On a branch the user stacked by hand, its PR goes into the branch below it. Don't rebase or retarget it unless asked.

Commit messages say what changed and why, start with an -ing verb, and end with ` - #<issue>`, e.g. `Removing the obsolete names - #182`.

## Recording why

Each fact has one home; link to it from elsewhere. A reason goes in the first of these that fits:

1. **A test** that fails if the decision is undone, with the reason in a comment.
2. **A comment beside the code**, project file or workflow: the reason in a line or two, then the issue number.
3. **`CLAUDE.md`:** a rule to follow, or intended behaviour Claude would otherwise report or "fix".
4. **The design doc**, only when there is no code to put it beside (something left out or removed, or a project-wide choice): the outcome, a sentence of why, and the issue or PR link.

Discussion stays in an issue labelled `decision` (create the label if missing), closed with "Decided: X, because Y". The PR body and commits say what changed and why. A changelog entry is one or two sentences, then a link.

Only the user adds rules to this file. An idea for one goes to the user in a line, not into a change.

## Before merging

- `/dotnet:review` reviews the branch against these rules and runs `/code-review` for correctness. The user chooses when to run it.
- `/close-session` runs once, before the merge: it checks CI and the PR body, records major decisions (never writing code), and asks to merge. After a yes it merges and runs `/sync-repo`.

## Before acting

Only the user decides to merge: never run `gh pr merge`, except in `/close-session` after a yes to merging that PR. Prepare releases with `/prep-release`. Only the user publishes a release: never tag or publish.

Usually the user writes the code in `src` and `apps`, and Claude writes tests and benchmarks. Commit, push, open a PR or edit a PR's body only when the user asks. Code in `src` and `apps` is the user's to commit unless they say Claude may; Claude may commit the other files it wrote. Stage only the files you changed, never the user's own edits, so `git add -A` is out.

Ask first before deleting files or branches, resetting history, force-pushing, changing CI workflows, or pushing to `main`.

Another repository's checkout, such as `../wrap`, is read-only unless the user says otherwise: other sessions may be working in it. Read its files, or its merged code with `git -C ../wrap show origin/main:<path>`. Don't switch its branch, pull, stash, reset, commit or write files there.
