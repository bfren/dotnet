---
name: update-plugin
description: Update the dotnet plugin in every repository
when_to_use: Update the installed dotnet plugin (dotnet@bfren-dotnet) to the latest commit on main in every repository in dotnet.code-workspace, and check that each one really is on it. Use for "update the plugin", "update the dotnet plugin everywhere", "am I on the latest plugin", /update-plugin.
context: fork
model: haiku
effort: low
background: false
---

# Update the dotnet plugin everywhere

This skill runs as a forked subagent: it can't see the conversation that started it and can't ask the user anything. Its final message is the report (see "Report"), so end with the report and nothing after it.

It works only in bfren/dotnet. If the current directory has no `dotnet.code-workspace`, change nothing, say so and stop.

Running it is the user's request to update the installed plugin for each folder in the workspace. That changes Claude Code's own files, not the repositories: never edit, commit, pull or switch branches in any of them.

## Steps

1. Read `dotnet.code-workspace` for the folders, and note the installed versions:

   ```bash
   claude plugin list --json    # entries with id "dotnet@bfren-dotnet": projectPath, version
   ```

   Match each folder to the entry whose `projectPath` is its full path, ignoring case and the direction of the slashes.

2. Refresh the marketplace once. Without this, an update compares against an old copy and says it is up to date:

   ```bash
   claude plugin marketplace update bfren-dotnet
   ```

   If it fails, stop and report the error: no update after it can be trusted.

3. In each workspace folder that has an entry, bfren/dotnet included, run the update in that folder. The shell can go back to the starting folder after each command, so put the `cd` in the same command:

   ```bash
   cd <folder> && claude plugin update dotnet@bfren-dotnet --scope project
   ```

   If one fails, carry on with the rest and report it. Don't install the plugin in a folder that has no entry: report it.

4. Check the result, whatever the updates said:

   ```bash
   git ls-remote https://github.com/bfren/dotnet.git refs/heads/main    # the latest commit
   claude plugin list --json                                            # the versions now installed
   ```

   A `version` is the first 12 characters of a commit. An install is up to date only if its `version` equals the first 12 characters of the latest commit.

## Report

First line: the latest commit, and whether every workspace folder is on it. Then one line per folder: `<old> → <new>`, or already up to date, or what went wrong, with the error.

Then list any entry for a folder outside the workspace that isn't on the latest commit, with its path: this skill doesn't update those.

If anything was updated, end with: sessions that are already open keep the old version until they are restarted.
