# Code Conciseness, Reuse and Type-Driven Simplification

Conciseness means **less to read and harder to misuse**, not fewer lines at the cost of safety.
Use this reference when writing, reviewing or refactoring Scala code, especially when a codebase
is largely produced by agents and tends to accumulate design commentary, umbrella records and
stringly-typed conventions.

## 1. Comments: current truth, not history

A source comment answers one of three questions:

- What invariant must stay true? (e.g. "add-only field; old snapshots decode to `None`")
- Why is the non-obvious choice necessary? (safety, compatibility, ordering, units)
- What must the caller never do? (scope, concurrency, trust boundary)

It does **not** carry change history. Keep design history in git, ADRs, issues or plan documents.

- Do not write plan/issue numbers, "moved here from", "introduced in vN", or previous behaviour in `.scala`.
- Do not restate what the code says (`// increment i`).
- Use one comment language and one markup style per file/repository. ScalaDoc uses backticks;
  never paste org-mode inline markers such as `=x=` or `~x~` into `.scala`.
- Keep one canonical explanation per fact. Duplicated comments drift.

```scala
// Bad: history + old-data narrative repeated on every field.
// Plan 123: added in revision 7; old journal/snapshots fall back to None.
model: Option[String] = None

// Good: current invariant + compatibility direction only.
/** `None` = unknown (legacy rows); never infer a concrete value. */
model: Option[String] = None
```

When a type or method has a long comment, ask which paragraphs are still a *contract*. Move the
rest to the design record or delete it. A short "why" that prevents a future bug is worth keeping.

## 2. Records and parameter walls

A single flat case class or constructor with dozens of fields is a hidden domain model. The
thresholds below are review signals, not hard gates:

| Signal | Likely problem | Prefer |
|---|---|---|
| case class with > ~12 fields | unrelated groups share one type; constructors cannot be checked | split by reason to change into small records |
| constructor / method with > ~12 parameters | positional/named noise; easy to pass the wrong field | a named request record or capability slices |
| `*Context` / `*Config` / `*State` with many `Option` ports | every consumer gets everything; wiring errors are invisible | traits or records that expose only the slice the consumer uses |
| 20+ `private var` + per-field getter/updater | boilerplate, partial updates, no atomic snapshot | one immutable `State` case class in a single `private var`, or a few grouped states |
| method forwarding every parameter unchanged to another method | pass-through layer with no behaviour | call the target directly, or take the same named object |

Split by **reason to change** (LLM settings, tool settings, compaction, vision, retry policy,
identity/coordinates) rather than by arbitrary size. A consumer should receive the slice it needs,
not a bag it must destructure. This makes missing wiring a compile error instead of a comment.

For actor-thread-confined mutable state, prefer:

```scala
private var state: LocalState = LocalState.empty
// LocalState is an immutable case class; update with state = state.copy(...)
```

over dozens of independent `var`s with `updateX` methods. One update is atomic within the actor
thread, and a snapshot is one value.

If a function's body only forwards arguments, delete the forwarding layer. If the same argument
list appears in several signatures, introduce a named request/context record once.

## 3. Type the invariants

Let the compiler reject the mistakes that comments currently warn about.

- **Same-shaped identifiers and coordinates**: wrap them in `opaque type` (Scala 3) or a value
  class (Scala 2) with zero-cost codecs. Typical examples: `TurnIndex`, `AcceptedTurnIndex`,
  `AttemptIndex`, `TurnId`, `ToolUseId`, `UserId`, `TenantId`. Two `Long`s that mean different
  things are a bug waiting to happen; `turnIndex` vs `acceptedTurnIndex` style pairs are the
  strongest signal.
- **Closed error sets**: use an `enum` / sealed ADT (`DomainError`) for business errors.
  `Either[String, A]` is acceptable only at the outermost presentation boundary; inside a module
  return `Either[DomainError, A]` and render `.message` at the edge. Tests and callers should be
  able to pattern-match the failure.
- **Mutually constrained flags**: if a `Boolean` pair can only take some combinations (for
  example "idempotent" requires "retry-safe", while "irreversible" forbids it), replace them
  with one enum/policy value and derive defaults. Make invalid states unconstructible rather than
  policing them with a reflection test.
- **Behaviour-changing booleans**: a naked `Boolean` parameter that selects between two
  behaviours often wants a named enum or two clearly named methods.

```scala
// Bad: two Longs that can be swapped silently.
case class Receipt(turnIndex: Long, attemptIndex: Long)

// Good: the compiler keeps them apart; codecs stay byte-compatible.
opaque type TurnIndex = Long
opaque type AttemptIndex = Long
```

## 4. One way to do one thing

An API or tool should have **one** canonical input representation and **one** decode path.

- For tool/request inputs, use a typed case class with a derived schema/decoder. Do not keep a
  hand-written JSON schema plus manual cursor parsing beside the derived type for the same API.
  If a tool cannot use the typed path, record the specific reason outside the hot path.
- Do not copy a helper into a second module as a "static mirror". Share it from the lowest
  common module. If mirroring is unavoidable, add a drift test that fails when the copies differ.
- Do not repeat the same neutral chain at every call site (for example
  `Effect.none.thenRun(...).thenNoReply()`). Add a small intent-named combinator
  (`ackAfterPersist`, `rejectEffect`) once; the empty/neutral part belongs inside the combinator,
  and call sites should read as intent rather than boilerplate.
- Use named constants/enums for internal closed vocabularies instead of string literals repeated
  across call sites.
- Keep acronym casing consistent inside a subdomain (`Llm` vs `LLM`), and import types instead
  of spelling fully-qualified names in every method body (keep FQN only for conflicts/interop).
- Prefer an existing project pattern over inventing a parallel abstraction.

## 5. When to abstract

Add an abstraction when it **removes duplication** or **makes an illegal state unrepresentable**.
Do not add it for ceremony:

- Do not introduce tagless-final or a second effect system unless the project already uses one or
  its effect boundary requires it; concrete `Future`/`IO` boundaries with typed errors are fine.
- Do not split files just to satisfy a line budget by creating pass-through wrappers. Split by
  responsibility.
- Keep pattern matches exhaustive; do not hide future cases behind `_ =>` when the ADT is closed.
- Prefer data and small functions over inheritance layers.

## 6. Review checklist

Before submitting a change, answer:

1. Do comments state current invariants and non-obvious "why" only? Any plan numbers, history or
   org-mode markup left in `.scala`?
2. Does any record/constructor exceed the signal thresholds? Can fields be grouped by reason to
   change or passed as a capability slice?
3. Are there same-typed IDs/indices/strings that should be opaque types or enums? Are there
   `Either[String, _]` outside the outermost boundary?
4. Are there independent flags whose combinations are constrained? Can they become one policy
   value?
5. Is there a second way to do the same input decode / wire mapping / helper? Is a forwarding
   method, duplicated template or repeated neutral chain still present where an intent-named
   combinator would do?
6. Does the change add an abstraction that duplicates an existing pattern or hides states behind
   wildcard matches?
