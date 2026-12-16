---
name: xml-docs
description: Write or fix XML doc comments
when_to_use: Write or correct XML doc comments (///) in a bfren .NET project so the NuGet IntelliSense text is accurate, then verify the build and the generated XML. Use whenever adding, editing, reviewing or fixing /// comments, <summary>, <param>, <returns>, <inheritdoc> or crefs, or for "document this", "fix the docs", CS1591/CS1574 warnings.
---

# XML doc comments

Every project has `GenerateDocumentationFile` on, and the comments become the NuGet IntelliSense text, so they must be accurate. Read the repository's `CLAUDE.md` first: it lists behaviour that is intended and must be documented, not reported, and any cref quirks of its own.

## Scope and safety

- When the user runs this skill, that is their permission to edit `///` lines in `src` and `apps`: don't ask again. It doesn't cover code changes. If you loaded the skill yourself, it gives no permission: `rules.md` ("Before acting") still applies.
- Change only `///` lines. Never change code, and never reorder or rename members while editing docs.
- Describe what the code does now. Read the member body before writing. If the code looks wrong, report it rather than documenting it.

## Content

- `<summary>`: one sentence in the imperative for methods ("Return…", "Compare…") and "Gets…" for properties.
- `<param>`, `<typeparam>` and `<returns>`: one each, matching the signature. Properties get no `<returns>`.
- `<returns>` covers every outcome, not only the usual one.
- `<exception>` says when it is thrown, e.g. `<exception cref="…"><paramref name="max"/> is not greater than <paramref name="min"/>.</exception>`.
- `<remarks>`: only for non-obvious behaviour such as null handling, allocation, culture or ranges. Wrap a code sample in `<code>` and escape generics in it as `&lt;T&gt;`.
- Recheck any remark that justifies a design choice against the code and the language as they are now.
- Write keywords as `<see langword="null"/>`, `true` and `false` the same way, and literals or expressions as `<c>…</c>` (so `<c>0</c>`, not `<see langword="0"/>`).
- Say "non-negative" rather than "positive" when `0` is included.

## Reuse

- Use `<inheritdoc/>` for interface or override members only after you have opened the base member and read its docs. If they are stale or describe another type, write explicit docs instead and report the stale base.
- Use `<inheritdoc cref="…"/>` for overload families. Point it at a member with the same parameter names, otherwise the `<param>` text is lost or wrong.
- Never let a property inherit from a method with parameters: the inherited `<param>` text describes arguments the property doesn't have.

## crefs

- A cref can point at an internal or private member, but IntelliSense users can't see those, so in public docs prefer `<c>…</c>` with the value.
- Apply the IDE0001 (simplify name) suggestions to the crefs you wrote: `dotnet format style <solution>.slnx --no-restore --severity info --diagnostics IDE0001 --include <file> [<file> …]`, passing only the files you changed. Over the whole project it also rewrites crefs in files you didn't touch. IDE0001 is a suggestion, so plain `dotnet format style` doesn't apply it, and `--diagnostics` stops `--severity info` applying anything else.

## Verify (both must be clean)

1. `dotnet build <project> --no-restore --no-incremental -warnaserror`: no warnings, including CS1572–CS1574, CS1580, CS1587 and CS1591.
2. In the generated `bin/Debug/<tfm>/<Assembly>.xml`, every `cref="…"` must resolve to the intended symbol prefix (`T:` type, `P:` property, `M:` method, `F:` field) and none may start with `!:` (unresolved). For example `grep -oE 'cref="[^"]*"' <file> | sort | uniq -c`.
