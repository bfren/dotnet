# dotnet
Shared functionality across my .NET projects.

## Workflows

Reusable GitHub workflows - each repository keeps a small caller file with its own triggers (`on:`, workflow inputs) and passes in its values.

| Workflow | Inputs | Notes |
|---|---|---|
| `test.yml` | `solution`*, `name`*, `configuration` (`Debug`), `dotnet-versions` (8, 9, 10, 11), `submodules` (`false`), `style` (`true`) | restore, style (`--verify-no-changes`), build, test, then `notify.yml` ("Tests Passed" / "Test Failed", skipped when the run is cancelled) |
| `prepare.yml` | `solution`*, `dotnet-versions` (8, 9, 10, 11), `submodules` (`false`), `style` (`true`) | restore, style, build `Release`, pack `Pack.csproj`, upload the `nupkgs` artifact |
| `notify.yml` | `name`*, `results`* (pass `${{ toJSON(needs.*.result) }}`), `success-message` (`<name> publish succeeded`), `failure-message` (`<name> publish failed`) | sends the failure message if any job failed or was cancelled, otherwise the success message |
| `workflow-cleanup.yml` | `days` (`60`) | deletes old workflow runs |

\* required. `name` is used for the notification username, e.g. `Wrap (GitHub)`.

`test.yml` and `prepare.yml` read a `Version` file from the repository root, so the repository needs one; `prepare.yml` also packs `Pack.csproj` with that version.

* `dotnet-versions`: the SDKs to install, one per line. Install only the ones the repository targets, which makes the job quicker.
* `submodules`: `false`, `true` or `recursive`, passed to `actions/checkout`.
* `style`: set `false` when the build enforces style (`EnforceCodeStyleInBuild`, `AnalysisLevel` pinned, `TreatWarningsAsErrors` under CI), so the build is the only style gate.

```yaml
jobs:
  test:
    uses: bfren/dotnet/.github/workflows/test.yml@main
    with:
      solution: "Wrap.slnx"
      name: Wrap
      dotnet-versions: 11.0.x # Wrap 2.x and later target net11.0 only
      style: false
    secrets: inherit
```

### Publishing to NuGet

NuGet trusted publishing only accepts a login from a workflow file in the package's own repository, so publishing is split:
`prepare` (shared, builds and uploads the `nupkgs` artifact) → `nuget` (in the repository: downloads `nupkgs`, then the `nuget-push` action) → `notify` (shared).
The `nuget` job needs `id-token: write` and `packages: write`, and the repository needs `NUGET_USER` and `SLACK_WEBHOOK` secrets.

The `nuget-push` action is a composite action, so its steps run in the repository's own job and NuGet accepts the login.
It logs in with `NuGet/login` (pinned to a commit hash) and pushes to NuGet and GitHub Packages.
Inputs: `packages-dir`\*, `nuget-user`\*, `dry-run` (`'true'` logs in without pushing), `github-token` (`github.token`).

```yaml
    steps:
    -
      uses: actions/download-artifact@v8
      with:
        name: nupkgs
        path: ${{ env.PACKAGES_DIR }}
    -
      uses: bfren/dotnet/.github/actions/nuget-push@main
      with:
        packages-dir: ${{ env.PACKAGES_DIR }}
        nuget-user: ${{ secrets.NUGET_USER }}
        dry-run: ${{ inputs.dry_run }} # empty on release, so this pushes
```

## Claude Code plugin

This repository is a Claude Code plugin marketplace (`bfren-dotnet`) with one plugin, `dotnet` (`plugins/dotnet`):

* `rules.md` - the conventions shared by every .NET repository (build and test, style, layout, Wrap, functional C#, culture, XML doc comments, tests, issues, branches and PRs, and where to record why). A `SessionStart` hook loads it into every session, so it also holds in cloud sessions and on a new machine. Each repository's `CLAUDE.md` keeps only its own sections. Claude Code cuts hook output over about 10,000 characters to a 2KB preview, so `rules-length.yml` fails CI when the file is over 9,800 bytes.
* `skills/` - shared skills, each described in its `SKILL.md`:
  * `wrap` and `xml-docs` - writing idiomatic Wrap code and XML doc comments.
  * `commit` (`/dotnet:commit`) - sorts uncommitted changes into batches with commit messages, stages one batch at a time for you to commit, then pushes the branch and opens its PR or updates the open one.
  * `review` (`/dotnet:review`) - reviews a branch against `rules.md` and runs `/code-review`, whenever you choose.
  * `task-to-pr` (`/dotnet:task-to-pr`) - takes a task to a reviewed PR: branch, code, commits, PR, then review rounds by a fresh Sonnet agent whose comments get fixed, answered and resolved. Running it is permission to change `src`, commit and push; you still merge.
  * `close-session` (`/close-session`) - run once before merging: checks CI and the PR body, and records major decisions.
  * `sync-repo` (`/sync-repo [all]`) - after merging: switches to `main`, pulls, and deletes merged branches.
  * `prep-release` (`/prep-release`) - prepares a release in a prep PR and a draft GitHub release.

Turn it on in each repository's checked-in `.claude/settings.json` (this repository does too, so `/sync-repo` runs here):

```json
{
  "extraKnownMarketplaces": {
    "bfren-dotnet": {
      "source": { "source": "github", "repo": "bfren/dotnet" }
    }
  },
  "enabledPlugins": {
    "dotnet@bfren-dotnet": true
  }
}
```

The plugin has no `version`, so each new commit on `main` is a new version. To try changes before pushing, run `claude --plugin-dir ../dotnet/plugins/dotnet` from a sibling repository.

## Rulesets

`rulesets/main.json` protects the default branch: no deletion or force push, signed commits, changes through a pull request (no approvals needed), and the `test / restore-build-test` check must pass (the `test` caller job running the shared `test.yml`).
Repository admins can bypass it.

Import it in each repository: Settings → Rules → Rulesets → New ruleset → Import a ruleset.

## Dependabot

`.github/dependabot.yml` keeps the actions used in this repository's workflows and the `nuget-push` action up to date: one grouped pull request a week, and only for releases at least 7 days old.
