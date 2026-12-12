---
name: wrap
description: Idioms for C# with Wrap
when_to_use: Idioms for writing C# with Wrap, the functional monad library (NuGet package Wrap). Use this skill whenever code uses or should use Wrap types or functions — Result<T>, Maybe<T>, Ok<T>, Failure, Some<T>, None, R.*, M.*, Monad<,>, [Failure("…")], Wrap.Extensions or Wrap.Linq — even if the user never mentions Wrap, and before writing or reviewing any such code. It lists which of several working forms the library's author prefers.
---

# Writing idiomatic Wrap

Wrap code that compiles can still be unidiomatic. Each entry below is **prefer** the first form, **not** the second, with the reason and where the repo backs it up. Paths are in the [Wrap repo](https://github.com/bfren/wrap).

For a method not listed here, read Wrap's cheat sheet, which has every method with a one-line example and what it returns: `../wrap/docs/cheat-sheet.md` if there is a `wrap` checkout beside this repository, otherwise `gh api repos/bfren/wrap/contents/docs/cheat-sheet.md -H "Accept: application/vnd.github.raw"`.

Namespaces: `using Wrap;` (types, `R`, `M`, `E`), `using Wrap.Extensions;` (`Map`, `Bind`, `Match`, …), `using Wrap.Linq;` only for query syntax.

Wrap 2.x types are C# 15 union structs: never `null`, `default(Maybe<T>)` is `None`, `default(Result<T>)` is a `Failure`. Drop any `is null` checks.

## Checking and reading values

| Prefer | Not | Why |
|---|---|---|
| `if (found is None)` | `if (found is not Some<User>)` | Says what it means, no type argument. `Maybe.Value.cs` (`TryGetValue(out None)`) |
| `result is Ok<int>(var x)` | `result.Value is Ok<int> ok` | `Value` boxes on every call; patterns call `TryGetValue`, which doesn't. `Result.cs`, `Maybe.cs` |
| `r switch { Ok<int>(var x) => …, Failure f => … }` | `if (r is Ok<int>) … else …` with a cast | The compiler checks a `switch` covers every case. `docs/maybe-and-result.md` |
| `flag.IsTrue()` on `Result<bool>`/`Maybe<bool>` | `flag is Ok<bool>(true)` | One call; false for `None`/`Failure`. `ResultExtensions.IsTrue.cs` |
| `maybe.UnwrapOr(0)` / `maybe.UnwrapOrElse(() => Load())` / `result.UnwrapOrElse(f => f.Message)` | a `switch` that only supplies a fallback, or the obsolete `Unwrap(fallback)` | Rust's `unwrap_or` and `unwrap_or_else`. `Unwrap()` with no argument now throws. `docs/maybe-and-result.md` |
| `x.Unwrap()` / `x.Expect("the port is set")`, only where a missing value is a bug | `x.Unsafe().Unwrap()` | `Unsafe()` on Maybe and Result was removed in 3.0. Both throw `UnsafeUnwrapException`. `docs/chaining.md` |
| `maybe.IsSomeAnd(x => x > 0)` / `result.IsOkAnd(x => x > 0)` | `maybe.Map(x => x > 0).IsTrue()` | One call, false for `None`/`Failure`. `MaybeExtensions.IsSomeAnd.cs` |

`Match` and `switch` are equally safe now: a `switch` over a union is checked for exhaustiveness. Use `switch` for statements or several lines, `Match`/`Map`/`Bind` inside a chain.

A case pattern needs its full type argument: `Some(var x)`, `Ok(var x)` and `Some { Value: var x }` don't compile (CS0305). When `T` is long, such as `Dictionary<string, List<int>>`, prefer `Match`, or add a `using` alias (`using UserMap = Wrap.Ok<Dictionary<string, List<int>>>;`, then `UserMap(var m) => …`).

## Creating values

| Prefer | Not | Why |
|---|---|---|
| `return user;` / `return R.Fail("…");` in a method returning `Result<User>` | `return R.Wrap(user);` / `return R.Fail<User>("…");` | `T` and `Failure` convert implicitly. `Result.Operators.cs` |
| `R.Wrap(x)` / `R.Fail<T>(…)` where there is no target type (lambdas, `var`, `.AsTask()`) | a cast `(Result<T>)x` | Type inference needs the explicit form. `BindAsync_Tests1.cs` |
| `R.True` / `R.False` / `R.Ok()` | `R.Wrap(true)`, `new Ok<bool>(true)` | Named; `R.Ok()` is "it worked" with no value (`docs/decisions.md`). `R.True.cs` |
| `M.Wrap(nullable)` | `x is null ? M.None : x` | `M.Wrap` turns `null` into `None`. `docs/maybe-and-result.md` |
| `M.None` (or `return M.None;`) | `new None()`, `default(Maybe<T>)` in normal code | Reads as intent. Use `default(Maybe<T>)` only when boxing to `object` (CLAUDE.md, IDE0004) |
| `R.Try(() => int.Parse(s, F.DisplayCulture))` | `try { … } catch (Exception ex) { return R.Fail(ex); }` | Same result, sets `Kind` from the exception. `R.Try.cs` |
| `M.Parse<int>(s)`, `M.ParseEnum<DayOfWeek>(s)` and the other `M.Parse…` | `int.TryParse(s, out var x) ? x : M.None`, `Enum.TryParse`, or the `M.ParseInt32` removed in 3.0 | Uses `F.DisplayCulture`, as they read what people type; pass `CultureInfo.InvariantCulture` as the second argument for text a machine wrote. `ParseEnum` is case-sensitive and gives `None` for a number that isn't a member. `docs/maybe-and-result.md` |
| `list.FirstOrNone()`, `dict.GetValueOrNone(k)` | `FirstOrDefault()` then a null check | No sentinel values. `docs/chaining.md` |
| `UserId.Wrap(42)` | `new UserId { Value = 42 }`, `42.WrapId<UserId>()` | Shortest, and uses `Wrap` like `M.Wrap`, `R.Wrap` and `Postcode.Wrap(…)` on any `Monad<TSelf, T>`. Keep `WrapId` for generic code that has only a number and an ID type parameter. `docs/decisions.md` |

## Chaining

| Prefer | Not | Why |
|---|---|---|
| `Inspect(x => …)`, `InspectNone(() => …)`, `InspectFailure(f => …)` | `IfSome`, `IfOk`, `IfNone`, `IfFailed` | Removed in 3.0. An exception thrown by the callback is ignored. `docs/chaining.md` |
| `Filter(test).Map(f)` / `.Bind(f)` | `MapIf(test, f)`, `BindIf(test, f)` | Obsolete. A method that only joins two others is dropped (`docs/decisions.md`). |
| `Bind(x => test(x) ? fTrue(x) : fFalse(x))` | `If(test, fTrue, fFalse)` | Obsolete. |
| `Match(fNone, x => test(x) ? fTrue(x) : fFalse(x))` | `MatchIf(fNone, test, fTrue, fFalse)` | Obsolete (`fFail` for a `Result`). |
| `result.MapFailure(f => f.WithMessage("…"))` | `result.OrElse(f => R.Fail<T>("…"))` | Rust's `map_err`: stays a `Failure`. Use `OrElse` to recover with a value. `docs/maybe-and-result.md` |
| `email.Map(Email.Parse).Transpose()` for a value that is optional but must be valid | `email.Match(fNone: () => R.Wrap(default(Maybe<Email>)), fSome: …)` | `Maybe<Result<T>>` to `Result<Maybe<T>>`: `None` gives `Ok(None)`. `Transpose()` on a `Result<Maybe<T>>` turns it back. `MaybeExtensions.Transpose.cs` |

## Lists

| Prefer | Not | Why |
|---|---|---|
| `maybes.Values()` / `results.Values()` | the obsolete `Filter()`, or a loop with `is Some<T>` | The unwrapped values; `None` and `Failure` items are dropped. `docs/chaining.md` |
| `results.Failures()`, `results.Partition()` | two passes with `Where` | `Partition()` gives `(values, failures)` in one read. |
| `results.Collect()` / `maybes.Collect()` | a loop that stops at the first failure | One `Result<IEnumerable<T>>` or the first `Failure`, as Rust's `collect`. `ids.Select(LoadAsync).CollectAsync()` awaits each in turn. `docs/chaining.md` |
| `strings.FilterMap(s => M.Parse<int>(s))` | `strings.Select(s => M.Parse<int>(s)).Values()` | Rust's `filter_map`, on any list. Not the obsolete two-callback `FilterMap(test, f)`, which is `Values().Where(test).Select(f)`. |

## Async

| Prefer | Not | Why |
|---|---|---|
| `R.True.AsTask()`, `maybe.AsTask()`, `dict.GetValueOrNone(k).AsTask()` | `Task.FromResult<Result<bool>>(true)` | `Maybe<T>` and `Result<T>` both have `AsTask()` (and `failure.AsTask<T>()`). `Result.cs`, `Maybe.cs` |
| `R.Fail<bool>(ex).AsTask()` | `Task.FromResult<Result<bool>>(R.Fail(ex))` | Same. `IsTrueAsync_Tests.cs`, `UnwrapAsync_Tests.cs` |
| `M.NoneAsTask<T>()` | `Task.FromResult<Maybe<T>>(M.None)` | Returns a cached task: no allocation. `M.None.cs` |
| In an `async` method, `return R.Fail(ex);` | `return await R.Fail<T>(ex).AsTask();` | `AsTask()` is only for non-`async` methods returning `Task<…>`. |
| `R.TryAsync(() => client.GetAsync(url))` | `try { await … } catch` returning `R.Fail(ex)` | `R.Try.cs` |
| `await GetUserAsync(1).MapAsync(u => u.Email).BindAsync(SendAsync)` | `var u = await GetUserAsync(1); var e = u.Map(…); return await e.BindAsync(…);` | Chains straight off the `Task<…>`. `docs/chaining.md` |
| On a hot path: `if (await GetAsync() is Ok<User>(var u)) …` | a `…Async` chain whose lambdas capture locals | Each capturing lambda allocates a closure, and each `…Async` step on a `Task<…>` is `(await t).Step(f)` plus a state machine. `ResultExtensions.Bind.cs` |

## LINQ (`using Wrap.Linq;`)

| Prefer | Not | Why |
|---|---|---|
| `from u in GetUser(1) from b in GetBasket(u) select new Order(u, b)` | `GetUser(1).Bind(u => GetBasket(u).Map(b => new Order(u, b)))` | Flat when a later step needs an earlier value. `docs/chaining.md` |
| `maybe.ToResult(() => R.Fail("…")).Map(…)` | `from x in maybe select …` hoping for a `Result` | A query on a `Maybe` stays a `Maybe`; a `Maybe` source becomes a `Result` only when a later `from` is a `Result` (`MaybeToResultExtensions`). `docs/migration-v2.md` |

## Failures

| Prefer | Not | Why |
|---|---|---|
| `R.Fail("Order {Id} was not found", id)` | `R.Fail($"Order {id} was not found")` | Keeps a template and `Args` for structured logging. `docs/maybe-and-result.md` |
| `[Failure("User {UserId} was not found", Kind = nameof(FailureKind.NotFound))] public static partial Failure UserNotFound(int userId);` | hand-written `R.Fail(…).WithContext(…).WithKind(…)` repeated at call sites | Generator sets context to `Class.Method()`, ends the message with a full stop, stores an `Exception` parameter and makes it `Error`. Placeholders must match parameter names (`WRAP001`–`WRAP007`). `docs/maybe-and-result.md`, `tests/Tests.Generators` |
| a built-in `FailureKind`: `Invalid` (bad input, a 400), `NotFound`, `Conflict`, `Unauthenticated`, `Forbidden`, `Unavailable`, `Timeout`, `Cancelled`, `Unexpected` | a made-up kind such as `"BadRequest"` | Middleware maps these. Only add your own as `new("MyApp.Name")`, prefixed. `FailureKind.cs` |
| `.WithContext(…)`, `.WithKind(…)`, `.WithLevel(…)`, `.WithMessage(…)`, `.WithArgs(…)` | `Ctx`, `Kind`, `Lvl`, `Msg`, `Arg` | Renamed in 2.0. `docs/migration-v2.md` |
| `logger.Log(failure)` / `logger.TryLog(failure)` on your own `ILogger` | `F.Log`, `R.Pass`, logging in `Audit`, or a hand-written `logger.Log(failure.Level.ToMsLevel(), …)` | `F.Log` was removed in 2.0, so there is nothing to set up globally. `Log` uses the failure's level, exception, template and arguments, in a scope named by its context; `TryLog` ignores anything the logger throws. `docs/decisions.md` |

## Monad<TSelf, T> wrapper types

Prefer `public sealed record class Postcode : Monad<Postcode, string>;` over a hand-written record with a `Value` property: it gets JSON, MVC binding and null checks for free (`tests/Tests.All/Json/MonadJsonConverter`, `tests/Tests.All.Mvc`). Create with `Postcode.Wrap("AB1 2CD")`. It is a record *class*, not a struct, and `Value` can't be `null`.

## Other 2.0 changes that still compile

- `MatchIf` takes `fTrue` before `fFalse` now, like `If` (`maybe.MatchIf(fNone, fTest, fTrue, fFalse)`). Positional calls written for 1.x swap the branches silently.
- `Bind`/`Map` on a list of `Maybe<T>` run on every item and keep the `None`s; use `Values()` to skip them.
- `maybe.UnwrapOrElse(() => …)`, not `Unwrap(() => …)`, which was removed in 3.0: `Unwrap()` now throws on `None`. Callback names are `fNone`, `fSome`, `fFail`, `fOk`, `fValue`.
- The names marked `[Obsolete]` in 2.x are removed in 3.0. `docs/migration-v3.md` lists each replacement.
- There is no `Either` in 3.0: for one of two values, declare a C# `union` of your own and `switch` over it, or use `Result<T>` when one side is a failure.

The full list is in `docs/migration-v2.md`.

## Inside the library

When changing Wrap itself, follow `docs/decisions.md` as well:

- Use `switch` over the union, not `M.Match`/`R.Match`, which only back the public `Match` extensions.
- In a sync `switch` on a `Result`, use `_ =>` with `GetFailure()`, not a `Failure f` arm, which slows the `Ok` path (see `R.Match`).
- Write `Some<T>(var x) => x`, never `Some<T> x => x.Value`, and let the implicit conversions build results. Wrap explicitly only where there is no target type or two conversions would be needed (`Failure` to `Maybe<Result<T>>`).
- Only `Map`, `Select` and `SelectMany` on `Result` catch exceptions from callbacks. Don't add catching elsewhere.
