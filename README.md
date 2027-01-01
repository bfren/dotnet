# dotnet
Shared functionality across my .NET projects.

## Workflows

Reusable GitHub workflows - each repository keeps a small caller file with its own triggers (`on:`, workflow inputs) and passes in its values.

| Workflow | Inputs | Notes |
|---|---|---|
| `test.yml` | `solution`*, `name`*, `configuration` (`Debug`), `dotnet-versions` (8, 9, 10, 11), `submodules` (`false`), `style` (`true`) | restore, style (`--verify-no-changes`), build, test, then `notify.yml` ("Tests Passed" / "Test Failed", skipped when the run is cancelled) |
| `prepare.yml` | `solution`*, `dotnet-versions` (8, 9, 10, 11), `submodules` (`false`), `style` (`true`) | restore, style, build `Release`, pack `Pack.csproj`, upload the `nupkgs` artifact |
| `docker.yml` | `name`*, `dotnet-version`*, `images`*, `platforms` (`linux/amd64`, `linux/arm64`) | builds each image on native runners and, on a release, publishes it to Quay.io and Docker Hub, then `notify.yml` |
| `workflow-cleanup.yml` | `days` (`60`) | deletes old workflow runs; where the repository's default token is read-only, the calling job needs `permissions: actions: write` |

\* required. `name` is used in the notification title, e.g. `Wrap: success`.

Notifications are sent to ntfy by [`notify.yml` in bfren/bfren](https://github.com/bfren/bfren/blob/main/.github/workflows/notify.yml), which needs an `NTFY_TOKEN` secret in each repository. `test.yml` and `docker.yml` call it at a commit hash, so a change to it reaches them only when that hash is updated here. A repository's own `publish.yml` calls it directly, at whatever ref that file names.

`prepare.yml` and `docker.yml` read a `Version` file from the repository root, so the repository needs one; `prepare.yml` also packs `Pack.csproj` with that version.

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
`prepare` (shared, builds and uploads the `nupkgs` artifact) → `nuget` (in the repository: downloads `nupkgs`, then the `nuget-push` action) → `notify` (shared, from bfren/bfren).
The `nuget` job needs `id-token: write` and `packages: write`, and the repository needs `NUGET_USER` and `NTFY_TOKEN` secrets.

The `nuget-push` action is a composite action, so its steps run in the repository's own job and NuGet accepts the login.
It logs in with `NuGet/login` (pinned to a commit hash) and pushes to NuGet and GitHub Packages.
Inputs: `packages-dir`\*, `nuget-user`\*, `dry-run` (`'true'` logs in without pushing), `github-token` (`github.token`).

```yaml
    steps:
    -
      uses: actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333 # v8.0.2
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

### Publishing Docker images

`docker.yml` works like bfren/docker's `build.yml`: each platform is built on its own native runner and pushed to Quay.io by digest, then joined into one image and copied to Docker Hub.
Nothing is tagged unless every image built on every platform. If only the copy to Docker Hub fails, re-run the failed job within 7 days.

* `dotnet-version`: passed to every Dockerfile as the `DOTNET_VERSION` build argument, so declare `ARG DOTNET_VERSION` and use it in `FROM`. Quote it, or YAML reads `11.0` as a number and drops the `.0`.
* `images`: a JSON list. Each image has a `name` (published as `quay.io/bfren/<name>` and `bfren/<name>`), a `dockerfile` and, for one stage of it, a `target`. The build context is the repository root.
* `platforms`: one per line. Only `linux/amd64` and `linux/arm64` are accepted, because Native AOT can't build under QEMU.

Only a published release pushes, and its tag must be `v` and the contents of the `Version` file. A run started any other way, e.g. by hand, is a dry run: it builds every image and checks both logins.
Each image is tagged with the version, and with `latest` if GitHub marks the release as the latest one. For a fix to an older major version, untick "Set as the latest release" when publishing it.

The app is compiled inside its Dockerfile, which picks the runtime from `TARGETARCH`.
The repository needs `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`, `QUAY_TOKEN` and `NTFY_TOKEN` secrets. Quay.io logs in as the repository owner, unless there is a `QUAY_USERNAME` secret too.
Quay.io creates a new repository as private, so make it public after the first push.

```yaml
name: Publish

on:
  release:
    types: [published]
  workflow_dispatch: # a dry run

# no concurrency group: a dry run waiting in the same group would cancel a waiting release (bfren/dotnet#114)

jobs:
  docker:
    uses: bfren/dotnet/.github/workflows/docker.yml@main
    with:
      name: Rivendell
      dotnet-version: "11.0"
      images: |
        [
          { "name": "rivendell", "dockerfile": "Dockerfile" },
          { "name": "rivendell-relay", "dockerfile": "deploy/relay/Dockerfile", "target": "relay" },
          { "name": "rivendell-tunnel", "dockerfile": "deploy/relay/Dockerfile", "target": "tunnel" }
        ]
    secrets: inherit
```

## Claude Code plugin

This repository is a Claude Code plugin marketplace (`bfren-dotnet`) with one plugin, `dotnet` (`plugins/dotnet`):

* `rules.md` - the conventions shared by every .NET repository (build and test, style, layout, Wrap, functional C#, culture, XML doc comments, tests, issues, branches and PRs, and where to record why). A `SessionStart` hook loads it into every session, so it also holds in cloud sessions and on a new machine. Each repository's `CLAUDE.md` keeps only its own sections. Claude Code cuts hook output over about 10,000 characters to a 2KB preview, so `rules-length.yml` fails CI when the file is over 9,800 bytes.
* `hooks/` - the hooks. `SessionStart` loads `rules.md`. Sub-agents, `/code-review`'s included, aren't given that, so `SubagentStart` gives each one the text in `subagent-start.json`: never open or print secrets files (#144).
* `skills/` - shared skills, each described in its `SKILL.md`:
  * `wrap` and `xml-docs` - writing idiomatic Wrap code and XML doc comments.
  * `chat` (`/dotnet:chat [topic]`) - talks something through without changing anything until you clearly say to go ahead. Only you can start it. It is an instruction, not a lock: unlike plan mode, nothing blocks an edit.
  * `commit` (`/dotnet:commit`) - sorts uncommitted changes into batches with commit messages, stages one batch at a time for you to commit, then pushes the branch and opens its PR or updates the open one.
  * `commit-close` (`/dotnet:commit-close`) - runs `commit` then `close-session` in one go: once you agree the batches it commits them, pushes, opens or updates the PR, does the `close-session` checks, merges the PR if they pass and runs `sync-repo`. Only you can start it.
  * `review` (`/dotnet:review`) - reviews a branch against `rules.md` and runs `/code-review`, whenever you choose.
  * `task-to-pr` (`/dotnet:task-to-pr`) - takes a task to a reviewed PR: branch, code, commits, PR, then review rounds, each `/code-review` beside a fresh agent (Opus first, then Haiku on the fixes only), whose findings get fixed, answered and resolved. Running it is permission to change `src`, commit and push, but it never merges.
  * `start-work` (`/dotnet:start-work <issue>`) - works through the issues a parent issue links to, in order: you agree one plan for them all, then for each a new sub-agent writes the code while the main session follows `task-to-pr` and `close-session`, doing every commit, comment and merge itself. It merges each PR without asking once the checks pass, and pauses if anything departs from the issue or an earlier decision. Only you can start it.
  * `close-session` (`/close-session`) - run once before merging: checks CI and the PR body, and records major decisions, but writes no code. Then asks whether to merge the PR, and after a yes merges it and runs `sync-repo`.
  * `sync-repo` (`/sync-repo [all]`) - after merging (`close-session` runs it for you): switches to `main`, pulls, and deletes merged branches.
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

To update the plugin in every repository in `dotnet.code-workspace`, run `/update-plugin` here. It then checks each installed version against `main`, so it doesn't rely on auto-update. It is in `.claude/skills`, not in the plugin, so that an old plugin can't mean an old copy of the skill (#128).

## Rulesets

`rulesets/main.json` protects the default branch: no deletion or force push, signed commits, changes through a pull request (no approvals needed), and the `test / restore-build-test` check must pass (the `test` caller job running the shared `test.yml`).
Repository admins can bypass it.

Import it in each repository: Settings → Rules → Rulesets → New ruleset → Import a ruleset.

## Artwork

[`artwork`](artwork/README.md) has the rules for my projects' logos and README banners, and the script that builds them.

## Dependabot

`.github/dependabot.yml` keeps the actions used in this repository's workflows and the `nuget-push` action up to date: one grouped pull request a week, and only for releases at least 7 days old.
