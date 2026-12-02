---
name: prep-release
description: Prepare a bfren .NET repository for release - check every change since the last tag, the Version bump and prerelease dependencies, bring the changelog and README up to date in a prep PR, and write the release notes into a draft GitHub release. Use for "prep for release", "prepare <repo> for release", "get <repo> ready to release", /prep-release <repo>.
argument-hint: "[<repo> ...]"
---

# Prepare a repository for release

Run from bfren/dotnet. Each argument is a sibling folder (`../wrap`, `../rnd`, `../jeebs/v10`, `../merlin`, `../mileage`, `../rqlite`). With no argument, use the current repository.

A release is a GitHub release, tagged `vX.Y.Z`, on `main` or on a maintenance branch such as Wrap's `v1`. Publishing it fires the repository's `publish.yml`: for most repositories that runs the shared `prepare.yml` (which reads the root `Version` file) and the `nuget-push` action, and Mileage builds a Docker image instead. There is no release PR.

The release branch is `main` unless the user names another. `main` is protected (signed commits, PRs only), so the `Version`, `CHANGELOG.md` and README changes go in a prep PR (step 5).

Running this skill is the user's request to create the prep issue, push the prep branch, open the prep PR and create or edit the draft release. Do nothing else: never merge a PR, create a tag, publish a release or push to the release branch. The user publishes the draft once the prep PR has merged.

## 1. Find the range and check the version

```bash
cd ../<repo>
git fetch --tags --quiet
gh repo view --json nameWithOwner -q .nameWithOwner                       # owner/name, for links
git describe --tags --abbrev=0 --match 'v*' origin/<branch>                # the latest tag, vPREVIOUS
git describe --tags --abbrev=0 --match 'v*' --exclude '*-*' origin/<branch> # the latest stable tag
cat Version
```

A branch can have the same name as a tag (e.g. `v1`), so use `refs/tags/vPREVIOUS` in the commands below. The range is `refs/tags/vPREVIOUS..origin/<branch>`. For a stable release after prereleases, use the latest stable tag instead, so the release covers every prerelease.

Work out the next version from the changes (step 3): a breaking change is a major bump, new features a minor one, fixes a patch. Prereleases are `X.Y.Z-beta.N` or `X.Y.Z-rc.N`. If `Version` already holds the next version, check it fits. Stop and ask if it doesn't fit, or if it isn't clear whether the next release is a prerelease.

## 2. Check the dependencies

A stable release must not depend on a prerelease package:

```bash
grep -nE -- '-(alpha|beta|rc|preview)' Directory.Packages.props
```

Any match (e.g. a Wrap release candidate, or Rqlite's beta) **blocks** a stable release. Don't fix it: carry on with steps 3, 4 and 6, but don't open the prep PR or create the draft, and report what blocks it. A prerelease may depend on prereleases.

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

Sort each change into what package users see (public API, behaviour, target frameworks, package dependencies and metadata - for the changelog) and build or development work (workflows, tests, tools, workspace - for the release notes only).

If no change is user-facing, stop and say there is nothing to release. Ask whether to make a build-only release anyway: its changelog entry says so in one line.

If there are open PRs into `<branch>`, list them and ask whether to wait for them or release without them.

## 4. Changelog and README

Every repository keeps a `CHANGELOG.md` in [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) format, as Wrap and Rnd do. If it's missing, create it with a short intro (as Wrap's) and this release's entry. Check that:

* `## [Unreleased]` becomes `## [X.Y.Z] - <today>` (`date +%F`), with an empty `## [Unreleased]` above it.
* The entry covers every user-facing change from step 3. Add what's missing, and fix entries the diff contradicts. Breaking entries start with `**Breaking:**`. Follow the changelog's own style, e.g. ending each entry with `(#<issue>)` as Wrap does but Rnd doesn't. A new changelog ends entries with `(#<issue>)`. Cite the issue a PR closes (its `closingIssuesReferences` from step 3), or the PR itself if it has none.
* The links at the bottom are `[Unreleased]: https://github.com/<owner>/<name>/compare/vX.Y.Z...HEAD` and `[X.Y.Z]: https://github.com/<owner>/<name>/compare/vPREVIOUS...vX.Y.Z`.
* For a prerelease, follow what the changelog already does. Wrap folds its prereleases into the stable entry: then leave `## [Unreleased]` and its link as they are, and only add or fix entries. With no precedent, give it its own entry.

Then the README. Check only the facts that step 3 changed, each against its source - not the whole README: install commands and versions, target frameworks, and examples of changed or removed members.

## 5. The prep PR

Follow "Issues, branches and stacked PRs" in the shared rules, with the base the release branch:

1. If a prep PR for this version is already open, add to it instead.
2. Create an issue `Prepping for release vX.Y.Z`.
3. In a worktree (`../<repo>-<issue>`), cut `<issue>-release-X.Y.Z` from `origin/<branch>` - not from the top of a stack, whose PRs aren't in this release (step 3).
4. Set `Version`, and commit only the prep files, signed:

   ```bash
   git commit -m 'Prepping for release vX.Y.Z - #<issue>' -- Version CHANGELOG.md README.md
   ```

   Never bypass signing. If it times out, tell the user and retry when asked.
5. Push, and open the PR with `--base <branch>`, `Closes #<issue>` and the release notes (step 6) in the body.

Never merge it.

## 6. Release notes

GitHub renders them, so write Markdown:

```markdown
**<Optional one-line summary>**

## Breaking changes
* <Verb>ing ... (#<issue>)

## Major updates
* <Verb>ing ... (#<issue>)

## Minor updates
* <Verb>ing ... (#<issue>)

## Documentation updates
* <Verb>ing ... (#<issue>)

## Build updates
* <Verb>ing ... (#<issue>)

## Development updates
* <Verb>ing ... (#<issue>)

**Full Changelog**: [vPREVIOUS...vX.Y.Z](https://github.com/<owner>/<name>/compare/vPREVIOUS...vX.Y.Z)
```

* Sort each change by what it touches:
  * **Breaking changes** - anything that makes users change their code or configuration.
  * **Major / Minor updates** - the packages themselves: Major for the most important changes, Minor for the rest.
  * **Documentation updates** - the README, XML doc comments and other documentation.
  * **Build updates** - workflows, packaging and publishing.
  * **Development updates** - tests, tools, analyzers and the workspace.
* Every bullet starts with an -ing verb, has no full stop, and ends with `(#<issue>)`, citing the issue as the changelog does. Leave out empty sections, and CI experiments.
* Always "updates", never "changes", except "Breaking changes".
* For a prerelease, say what changed since the previous prerelease. For a stable release after prereleases, cover everything since the previous stable release, and say so (as Wrap v2.0.0 does).
* `gh release view v11.0.1 -R bfren/rnd` and `gh release view v2.0.0 -R bfren/wrap` are good examples.

## 7. Draft release

Write the notes to a temporary file outside the repository, then:

```bash
gh release view vX.Y.Z --json isDraft   # a published release: stop, that version is out
gh release create vX.Y.Z --draft --target <branch> --title vX.Y.Z --notes-file <file>   # add --prerelease for -beta and -rc
gh release edit vX.Y.Z --target <branch> --notes-file <file>                            # if a draft already exists
```

A draft doesn't fire `published`, and the tag is only created from the tip of `<branch>` when the user publishes it, after the prep PR has merged.

Where `publish.yml` has a `dry_run` input, offer `gh workflow run publish.yml --ref <branch> -f dry_run=true` to check the NuGet login. Don't run it unasked.

## 8. Report

For each repository give the release notes in a code block, and list:

* what was changed (files, and what was added to the changelog or README)
* every check that failed, was skipped or could not be run, and why
* the prep PR link and the draft release link
* what's left before publishing - e.g. merging the prep PR, a blocking prerelease dependency, open PRs left out
