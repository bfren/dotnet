---
name: prep-release
description: Prepare a repository for release
when_to_use: Prepare a bfren .NET repository for release - check every change since the last tag, the Version bump and prerelease dependencies, bring the changelog and README up to date in a prep PR, and write the release notes into a draft GitHub release. Use for "prep for release", "prepare <repo> for release", "get <repo> ready to release", /prep-release <repo>.
argument-hint: "[<folder> ...]"
---

# Prepare a repository for release

Run it in the repository you're releasing, which turns on the `dotnet` plugin in its `.claude/settings.json`. With no argument, prepare that repository. To prepare others in the same run, name their folders beside it (`../wrap`, `../rnd`, `../jeebs/v10`, `../merlin`, `../mileage`, `../rqlite`). bfren/dotnet has no releases.

A release is a GitHub release, tagged `vX.Y.Z`, from `main` or from a maintenance branch named `v<major>`, such as Wrap's `v1`. Publishing it fires the repository's `publish.yml`: for most repositories that runs the shared `prepare.yml` (which reads the root `Version` file) and the `nuget-push` action, and Mileage builds a Docker image instead. There is no release PR.

The skill releases the branch that is checked out, `<branch>` below: `main`, or a maintenance branch such as `v1`. If the checkout is on any other branch, stop and tell the user that prep-release has to run on `main` or a maintenance branch. `main` is protected (signed commits, PRs only), and a maintenance branch is released the same way, so the `Version`, `CHANGELOG.md` and README changes go on a release branch cut from `<branch>`, in a prep PR into it (steps 4 and 5).

Read the repository's `CLAUDE.md` first: where it differs (e.g. Claude doesn't commit and the user commits and signs), it wins.

Running this skill is the user's request to create the prep issue, push the release branch, open the prep PR and create or edit the draft release. Do nothing else: never merge a PR, create a tag, publish a release or push to `<branch>`. The user publishes the draft once the prep PR has merged.

## 1. Find the range and check the version

```bash
cd <folder>   # only for another repository named as an argument
git branch --show-current   # <branch>: main or v<major>, otherwise stop, as above
git status --short          # must print nothing: otherwise stop
git pull
git fetch --tags --quiet
gh repo view --json nameWithOwner -q .nameWithOwner                       # owner/name, for links
git describe --tags --abbrev=0 --match 'v*' origin/<branch>                # the latest tag, vPREVIOUS
git describe --tags --abbrev=0 --match 'v*' --exclude '*-*' origin/<branch> # the latest stable tag
git -c versionsort.suffix=- tag --sort=-v:refname | head -1               # the newest tag anywhere; the suffix sorts v2.0.0-rc.3 below v2.0.0
git show origin/<branch>:Version
```

If the checkout has uncommitted changes, stop and say so: they may be another session's work, and switching branches would carry them onto the release branch.

On `main`, if the newest tag isn't `vPREVIOUS`, it is on another branch (`git branch -r --contains refs/tags/<tag>`), e.g. prereleases from a feature branch. Say which branch, and ask before going on.

A branch can have the same name as a tag (e.g. `v1`), so use `refs/tags/vPREVIOUS` in the commands below. The range is `refs/tags/vPREVIOUS..origin/<branch>`. For a stable release after prereleases, use the latest stable tag instead, so the release covers every prerelease.

Work out the next version from the changes (step 3): a breaking change is a major bump, new features a minor one, fixes a patch. Prereleases are `X.Y.Z-beta.N` or `X.Y.Z-rc.N`. A maintenance branch keeps its major version: `v1` only releases `1.Y.Z`. If `Version` already holds the next version, check it fits. The new version must sort above `vPREVIOUS`: prerelease parts compare number by number, so `1.0.0-beta.1` is older than Merlin's date-based `1.0.0-beta.22120901`, and NuGet would treat it as older. Stop and ask if it doesn't fit, or if it isn't clear whether the next release is a prerelease.

## 2. Check the dependencies

A stable release must not depend on a prerelease package:

```bash
grep -nE 'Version="[^"]*-' Directory.Packages.props   # any version with a prerelease label
grep -rn 'Include="<package>"' src/                    # for each match: is it used by a packed project?
```

A match that a project in `src` references, directly or through `src/Directory.Build.props` (e.g. a Wrap release candidate, or Rqlite's beta in Jeebs), **blocks** a stable release. Packages used only by `apps` or `tests` are never packed, so they don't block it (e.g. the Jeebs beta in Rqlite's apps). Don't fix it: carry on with steps 3, 4 and 6, but don't open the prep PR or create the draft, and report what blocks it. A prerelease may depend on prereleases.

For a dependency update, say which version it is and link to its release - don't read the dependency's sources or history.

## 3. Read every change

```bash
git log --format='%h %s%n%b' refs/tags/vPREVIOUS..origin/<branch>
git diff --stat refs/tags/vPREVIOUS origin/<branch>
git diff refs/tags/vPREVIOUS origin/<branch> -- . ':!.github' ':!Version' ':!CHANGELOG.md'
gh pr view <number> --json number,title,body,baseRefName
```

Read the diff, not just the commit and PR messages. To find the PRs, list every PR merged since the tag, into any branch, and keep those whose merge commit is in `origin/<branch>` but not in the tag:

```bash
gh pr list --state merged --limit 200 --search "merged:>=<date>" --json number,title,body,mergeCommit,closingIssuesReferences   # <date>: git log -1 --format=%cI refs/tags/vPREVIOUS
git merge-base --is-ancestor <oid> origin/<branch>      # must succeed
git merge-base --is-ancestor <oid> refs/tags/vPREVIOUS  # must fail
```

Don't filter with `--base <branch>`, and don't rely on the `Merge pull request #N` commits: stacked PRs merge into the branch below them, and several can share one merge commit. The date search also finds PRs merged just before the tag, or into another branch such as `v1`, which the two checks drop.

Sort each change into what users of the packages, or of the app, see (public API, behaviour, features, configuration, target frameworks, dependencies and package metadata - for the changelog) and build or development work (workflows, tests, tools, workspace - for the release notes only).

If no change is user-facing, stop and say there is nothing to release. Ask whether to make a build-only release anyway: its changelog entry says so in one line.

If there are open PRs into `<branch>`, list them and ask whether to wait for them or release without them.

## 4. Changelog and README

Make these changes on a release branch cut from `<branch>`. Its name holds the version, so settle that first: if steps 1 and 3 don't make it obvious (`Version` isn't bumped yet and the changes could fit more than one bump, or it isn't clear whether this is a prerelease), ask the user which version to use before cutting the branch.

1. If a prep PR for this version is already open, ask "shall I switch to `<its branch>`?", then on a yes `git switch <its branch>`, `git pull`, and add to it.
2. Otherwise create an issue `Prepping for release vX.Y.Z`, and cut the release branch from the `<branch>` you pulled in step 1: `git switch -c <issue>-release-X.Y.Z`.

If step 2 blocked the release, create no issue or branch and change no files: sessions share the checkout, so uncommitted changes on `<branch>` would follow the next session that switches branches. Write the changelog entry and README changes into the report (step 8) instead.

Every repository keeps a `CHANGELOG.md` in [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) format, as Wrap and Rnd do. If it's missing, create it with a short intro (as Wrap's) and this release's entry. Check that:

* `## [Unreleased]` becomes `## [X.Y.Z] - <today>` (`date +%F`), with an empty `## [Unreleased]` above it.
* The entry covers every user-facing change from step 3. Add what's missing, and fix entries the diff contradicts. Breaking entries start with `**Breaking:**`. Follow the changelog's own style, e.g. ending each entry with `(#<issue>)` as Wrap does but Rnd doesn't. A new changelog ends entries with `(#<issue>)`. Cite the issue a PR closes: its `closingIssuesReferences` from step 3, or else the `Closes #<issue>` in its body (GitHub only fills `closingIssuesReferences` for a PR into `main`, or one linked by hand), or else the PR itself.
* Each entry is one or two sentences, then any link (`rules.md` - "Recording why"), as step 6 copies it word for word into the release notes. Shorten a longer one, first checking that any detail you cut is in the migration guide, the docs or the XML docs.
* The links at the bottom are `[Unreleased]: https://github.com/<owner>/<name>/compare/vX.Y.Z...HEAD` and `[X.Y.Z]: https://github.com/<owner>/<name>/compare/vPREVIOUS...vX.Y.Z`.
* For a prerelease, follow what the changelog already does. Wrap folds its prereleases into the stable entry: then leave `## [Unreleased]` and its link as they are, and only add or fix entries. With no precedent, give it its own entry.

Then the README. Check only the facts that step 3 changed, each against its source - not the whole README: install commands and versions, target frameworks, and examples of changed or removed members.

## 5. The prep PR

On the release branch from step 4:

1. Set `Version`, and commit only the prep files, signed. Add them first: a new `CHANGELOG.md` is untracked, and `git commit -- <path>` only takes tracked files.

   ```bash
   git add Version CHANGELOG.md README.md
   git commit -m 'Prepping for release vX.Y.Z - #<issue>' -- Version CHANGELOG.md README.md
   ```

   Never bypass signing. If it times out, tell the user and retry when asked.
2. Push (`git push -u origin HEAD`), and open the PR with `--base <branch>`, `Closes #<issue>` and the release notes (step 6) in the body.

Never merge it.

## 6. Release notes

The notes reuse the changelog entry from step 4, so the two never disagree. GitHub renders them, so write Markdown:

```markdown
**<Optional one-line summary>**

### Added

- <the changelog entries, copied as they are>

### Changed

- ...

## Build and development updates

* <Verb>ing ... (#<issue>)

**Full Changelog**: [vPREVIOUS...vX.Y.Z](https://github.com/<owner>/<name>/compare/vPREVIOUS...vX.Y.Z)
```

* Copy the entry's `###` sections (`Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`, `Security`) and their entries word for word. To change the wording, change the changelog first. Make relative links absolute (`https://github.com/<owner>/<name>/blob/<branch>/<path>`), since they don't resolve in a release.
* **Build and development updates** lists what the changelog leaves out: workflows, packaging, tests, tools and the workspace. Each bullet starts with an -ing verb, has no full stop, and ends with `(#<issue>)`. Leave out CI experiments, and the whole section when it's empty.
* For a prerelease, cover what changed since the previous prerelease. Where the changelog folds prereleases into the stable entry (step 4), copy only the entries added since then. For a stable release after prereleases, cover everything since the previous stable release, and say so in the summary.

## 7. Draft release

Write the notes to a temporary file outside the repository, then:

```bash
gh release view vX.Y.Z --json isDraft   # a published release: stop, that version is out
gh release create vX.Y.Z --draft --target <branch> --title vX.Y.Z --notes-file <file>   # add --prerelease for -beta and -rc
gh release edit vX.Y.Z --target <branch> --notes-file <file>                            # if a draft already exists; add --prerelease or --prerelease=false to match the version
```

A draft doesn't fire `published`, and the tag is only created from the tip of `<branch>` when the user publishes it, after the prep PR has merged.

Where `publish.yml` has a `dry_run` input, offer `gh workflow run publish.yml --ref <branch> -f dry_run=true` to check the NuGet login. Don't run it unasked.

## 8. Report

For each repository give the release notes in a code block, and list:

* what was changed (files, and what was added to the changelog or README), or for a blocked release the changelog entry and README changes it will need
* every check that failed, was skipped or could not be run, and why
* the prep PR link and the draft release link
* what's left before publishing - e.g. merging the prep PR, a blocking prerelease dependency, open PRs left out, and changing the changelog's release date if it is published on a later day
