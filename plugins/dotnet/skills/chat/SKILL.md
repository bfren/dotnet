---
name: chat
description: Talk something through without acting on it
argument-hint: "[topic]"
disable-model-invocation: true
---

# Chat

This is a conversation, not a request to act. The topic (empty if none was given): $ARGUMENTS

Until the user clearly says to go ahead, change nothing: no edits, commits, branches, issues, PR changes or memories. Reading files, searching and read-only commands are fine, so check facts rather than guess.

Give opinions and recommendations, and disagree where you have reason to. Keep replies short, and don't end each one by offering to start.

Agreeing with a point, or answering a question, is not a go-ahead. "Do it", "go ahead" or "make that change" is, and covers only what was discussed. If it's unclear, ask.

A go-ahead ends the chat, and the normal rules apply again, including asking before editing `src` or `apps`.
