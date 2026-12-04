---
name: sync-repos
description: Bring bfren .NET checkouts back in line with GitHub - if the checked-out branch's PR has merged and the branch was deleted on GitHub, switch back to main and pull, and delete local branches whose PRs have merged. Run in a repository for that repository, or in bfren/dotnet with `all` or a repository's name. Use for "sync the repos", "reset and pull", "tidy up branches", /sync-repos.
argument-hint: "[all | <repo> ...]"
context: fork
model: haiku
effort: low
background: false
---

# Sync checkouts with GitHub

This skill runs as a forked subagent: it can't see the conversation that started it and can't ask the user anything. Everything it needs is here: the argument below and the repository it starts in (the current directory). Its final message is the report (see "Report"), which the main conversation passes on to the user, so end with the report and nothing after it.

The argument (empty if none was given): $ARGUMENTS

## Which repositories

- **In bfren/dotnet** (its root holds `dotnet.code-workspace`): the argument picks the repositories. `all` is every folder in `dotnet.code-workspace`, bfren/dotnet included. Otherwise match each name, ignoring case, against a folder's `name` or the last part of its `path` (`wrap` is `../wrap`, `jeebs` is `../jeebs/v10`). With no argument, or a name that matches nothing, change nothing: report that a repository is needed, list the folder names in `dotnet.code-workspace`, and stop.
- **In any other repository**: act on that repository only. If an argument was given, say in the report that it was ignored.

Running this skill is the user's request, for each of those repositories, to switch from a merged branch back to its base, pull, delete local branches whose PRs have merged, after the checks below, and add the `decision` label where it is missing. Nothing else: never commit, push, stash, reset or delete a remote branch.

## For each repository

Don't `cd`: name the repository in every command instead, so each one acts on the right repository and needs no change of folder. `<folder>` is the folder's `path` from `dotnet.code-workspace`, resolved against the folder that holds `dotnet.code-workspace` (in any other repository, `.`). `<repo>` is its GitHub repository (`bfren/wrap`), from `git -C <folder> remote get-url origin`. Give `git` the folder with `-C <folder>` and `gh` the repository with `-R <repo>`.

```bash
git -C <folder> status --porcelain     # uncommitted work: anything printed blocks a switch
git -C <folder> fetch --prune          # forgets remote branches deleted on GitHub
git -C <folder> branch -vv             # "[origin/<branch>: gone]" marks a branch deleted on GitHub
```

A **merged branch** is a local branch that is `gone` and has a merged PR whose head is the local tip:

```bash
gh pr list -R <repo> --head <branch> --state merged --json number,baseRefName,headRefOid
```

Squash and rebase merges leave the branch looking unmerged to git, which is why the check goes through the PR.

`git branch -D` deletes commits that exist nowhere else, so only ever run it behind a check that the local tip is exactly the PR's `headRefOid`, in the same command:

```bash
test "$(git -C <folder> rev-parse <branch>)" = <headRefOid> && git -C <folder> branch -D <branch>
```

If the check fails, nothing is deleted: the branch has commits the PR never had, so it is not a merged branch. Leave it and report it.

### The checked-out branch

- **`main` or a maintenance branch (`v<major>`, such as `v1`)**: `git -C <folder> pull --ff-only`.
- **A merged branch**: if `git -C <folder> status --porcelain` printed nothing, switch to the PR's `baseRefName` if it is `main` or `v<major>`, otherwise to `main` (its base was a stacked branch that has merged too), then pull and delete it:

  ```bash
  git -C <folder> switch <base>
  git -C <folder> pull --ff-only
  test "$(git -C <folder> rev-parse <branch>)" = <headRefOid> && git -C <folder> branch -D <branch>
  ```

  If there is uncommitted work, leave the branch checked out and report it.
- **Anything else** (an open PR, no PR, `gone` with no merged PR, or a tip that differs from the PR's head): leave it. Another session may be working on it.

### The decision label

Decisions are tracked as issues labelled `decision` (`rules.md` - "Issues, branches and stacked PRs"), so every repository needs the label. If `gh label list -R <repo> --search decision` doesn't list it, create it as bfren/dotnet has it:

```bash
gh label create -R <repo> decision --color 5319e7 --description "An open choice: settle it, then write the outcome into the docs"
```

### Other local branches

Delete each merged branch with the checked `git -C <folder> branch -D <branch>` command above. Leave every other branch, including branches with no upstream, and list them in the report.

If `git -C <folder> pull --ff-only` fails (the local branch and GitHub have diverged), stop for that repository and report it.

## Report

One line per repository: the branch it is on now, what was pulled (`<old>..<new>`, or up to date), branches deleted, and branches left with the reason for each. Then the open decisions across every repository (`gh search issues --owner bfren --label decision --state open`), one line each with the repository and issue. Then list anything that needs the user: uncommitted work, diverged branches, `gone` branches with no merged PR.
