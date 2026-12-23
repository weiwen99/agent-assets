# Rust Guideline Catalog

Snapshot 2026-12-23. Distilled from Microsoft Pragmatic Rust Guidelines v2026.6, Google Rust Style Guide, Rust API Guidelines, Rust Style Guide, and the Cargo / Clippy / rustfmt books. Rule IDs in parentheses refer to upstream (`M-*` Microsoft, `C-*` Rust API Guidelines).

Precedence: `SKILL.md` → official Rust Style Guide and API Guidelines → Microsoft → Google. Google clauses tagged `[chrome]` / `[Fuchsia]` apply only inside those codebases.

## Universal

- Follow upstream Rust Style Guide and Rust API Guidelines (M-UPSTREAM-GUIDELINES). Verify statically: rustc + Clippy lints, rustfmt, `cargo audit`/`cargo deny`, `cargo hack`, `cargo machete`/udeps, Miri for unsafe (M-STATIC-VERIFICATION).
- Local lint overrides use `#[expect(lint, reason = "...")]`, not `#[allow]`; `allow` is for generated code and macro output (M-LINT-OVERRIDE-EXPECT).
- Public types implement `Debug`; secret-bearing types implement redacted `Debug` with a test; readable types implement `Display`; errors implement `Display + Error` (M-PUBLIC-DEBUG, M-PUBLIC-DISPLAY).
- Names: `UpperCamelCase` types/traits/variants, `snake_case` functions/modules/locals, `SCREAMING_SNAKE_CASE` constants; acronyms are words (`Uuid`, `HttpClient`). No weasel words (`Service`, `Manager`, `Factory`, `Helper`, `Util`); short names (≤2 meaningful words, no module-name prefix); abbreviations only if common (M-WEASEL-WORDS, M-SHORT-NAMES).
- Accessors: `foo()`, `foo_mut()`, `set_foo(T)`, `take_foo()`, `replace_foo(T) -> T`, `with_foo(|x| ..)` / `with_mut_foo`; no `get_foo`. Conversions: `as_` (cheap, borrow→borrow), `to_` (expensive, borrow→owned), `into_` (consumes). Constructors: `new`, `try_new`, `with_foo`, `from_foo`; error types `VerbObjectError` (`ParseBoolError`). (C-CONV, C-GETTER, C-CTOR)
- Implement a std trait rather than a custom method when one matches (`FromStr`, `Display`, `From`); pair important `From` impls with an explicit constructor; implement `len()` together with `is_empty()`; option-bag structs implement `Default`; derive where possible (C-COMMON-TRAITS, C-FROM-STR).
- Receiver-less computation is a free function; associated functions are for construction. Core functionality is inherent; trait impls forward to inherent methods (M-REGULAR-FN, M-ESSENTIAL-FN-INHERENT).
- Parameter order consistent: call-specific first, ubiquitous dependencies (logger/handle) last, closures last, at most one closure per function (M-PARAMETER-CONSISTENCY).
- Magic constants are named or documented with why and the external contract they depend on (M-DOCUMENTED-MAGIC).
- Logging: structured `tracing` events with message templates, event names `<component>.<operation>.<state>`, OTel semantic field names where they exist; redact secrets/PII (M-LOG-STRUCTURED). Production paths use telemetry, not `println!`/`dbg!`; CLI stdout is UI (M-LOG-NOT-PRINT).

## Library API

- Public types and futures are `Send`; native handle wrappers expose `unsafe` conversion escape hatches (M-TYPES-SEND, M-ESCAPE-HATCHES).
- Don't leak third-party types in public API; std types first. Exceptions: feature-gated ecosystem interop (e.g. serde), umbrella crates (M-DONT-LEAK-TYPES). Don't re-export other crates' items; no glob re-exports; no `prelude` modules (M-FOREIGN-REEXPORTS, M-NO-GLOB-REEXPORTS, M-NO-PRELUDE).
- Accept flexible read-only inputs: `impl AsRef<Path/str/[u8]>` (parameters only, never struct fields), `impl RangeBounds<T>`, `impl IntoIterator` for library iteration, `impl Read`/`Write` and other sans-IO traits (M-IMPL-ASREF, M-IMPL-RANGEBOUNDS, M-IMPL-IO).
- Avoid visibly nested generic types and smart pointers in public APIs (`Rc`, `Arc`, `Box`, `RefCell`); preference order concrete types > generics > `dyn Trait`; keep type parameters out of struct fields (M-SIMPLE-ABSTRACTIONS, M-AVOID-WRAPPERS, M-DI-HIERARCHY).
- Errors are canonical structs: context accessors, backtrace, upstream cause, `From` impls; callers use `?`; `map_err` only to add context; don't expose an exhaustive `ErrorKind` enum (M-ERRORS-CANONICAL-STRUCTS, M-FROM-ERROR).
- Builders: 4+ optional construction parameters → `Foo::builder(deps: impl Into<FooDeps>) -> FooBuilder`; required parameters on `Deps`/`builder(...)`; setters infallible, named after the field; `build() -> Result<Foo, Error>` performs validation including cross-field checks (M-INIT-BUILDER, M-BUILD-RESULT). 4+ constructor parameters → group into named types (M-INIT-CASCADED).
- Services are cheap `Clone` via `Arc<Inner>`, never deep-copied (M-SERVICES-CLONE).
- Modules balanced: essential items at crate root, rest grouped by domain/use case, not by kind (no `traits.rs`/`errors.rs` folders) (M-BALANCED-MODULES).
- Custom collections implement the iterator traits: `IntoIter`/`Iter`/`IterMut`, `iter`/`iter_mut`/`into_iter`, `IntoIterator` for value/`&`/`&mut`, `FromIterator`, `Extend`, plus `DoubleEndedIterator`/`ExactSizeIterator` where applicable; honest `size_hint` (M-COLLECTION-TRAITS).
- Prefer `async fn` over `fn -> impl Future` where viable; keep hot async stacks small (box large futures) (M-ASYNC-FN, M-ASYNC-STACK-SIZE).
- Newtypes guard invariants: fallible constructor (`try_new`, `TryFrom`, `FromStr`), no infallible `From`; distinguish semantic types (`Miles` vs `Kilometers`); use `PathBuf`/`Path` and `OsString` for OS data; keep numeric primitives at public boundaries when wrapped types add no meaning (M-STRONG-TYPES, M-STRONG-TYPES-GUARD).
- I/O, clocks, entropy, environment sit behind a trait/enum core (sans-IO, mockable); test doubles and safety overrides are behind a `test-util` feature; `new_mocked()` returns `(Self, MockCtrl)` (M-MOCKABLE-SYSCALLS, M-TEST-UTIL).
- Public-API tests live in `tests/`, not `mod tests` (M-INTEGRATION-TESTS).
- Avoid statics/thread-locals for correctness-bearing state; statics only as performance caches (M-AVOID-STATICS).
- Libraries work out of the box: no extra tools or required env vars for default builds on Tier 1 targets; generated sources are vendored; `-sys` crates build via `cc`, embed upstream source, pre-generate bindgen glue, make external tools optional, verify hashes (M-OOBE, M-SYS-CRATES).
- Features are additive: every combination works; a feature never disables or alters public items; use a `std` feature rather than a `no-std` feature; bare feature names (`std`, `serde`), never placeholder-style (`use-std`) (M-FEATURES-ADDITIVE, C-FEATURE).

## Applications

- Application code favors simplicity and directness: concrete types, `String`/`&str`, `Vec`, `&[T]`; `impl Into<T>` almost never in app parameters; no speculative generics or traits used only for organization (Google; Microsoft M-RUST-SHAPED).
- One app-level error type (`anyhow`, `eyre`, `ohno`); don't mix; crates shared beyond the app still return canonical error types (M-APP-ERROR).
- Server apps: `mimalloc` as `#[global_allocator]` when benchmarks justify it; compile with the highest `target-cpu` the deployment environment guarantees via `.cargo/config.toml` (applications only) (M-MIMALLOC-APPS, M-TARGET-CPU).

## Correctness and unsafe

- Soundness is absolute; no unsound safe API (M-UNSOUND). `unsafe` only for novel abstractions, benchmarked performance, or FFI/platform calls; never to bypass the borrow checker, `Send`, or lifetimes (M-UNSAFE). `unsafe` marks UB risk, not "dangerous to call" (M-UNSAFE-IMPLIES-UB).
- Every unsafe block: `// SAFETY:` comment stating the invariant; unsafe functions/traits: `# Safety` docs; keep unsafe isolated in a small crate; novel abstractions must survive adversarial safe code (panicking `Drop`, broken `Deref`/`Clone`) and pass Miri.
- Panics stop the program, not exception flow (M-PANIC-IS-STOP). Programming errors and contract violations panic (M-PANIC-ON-BUG); expected failures return `Result`/`Option`. `catch_unwind` is a last resort, never control flow (does nothing under `panic = "abort"`) (M-PANIC-CONTINUATION). Panic messages carry context and values (M-PANIC-MESSAGE).
- Poisoned locks are fatal; don't reach into poison (Google).
- No unstable features (Google). `const fn` only when it can stay const. Never run code before `main()` (no `ctor`-style tricks). Use `#[non_exhaustive]` on public enums and public-field structs that may grow; `#[must_use]` where ignoring the result is wrong.
- Don't overuse type inference: annotate `.into()`, `.parse()`, complex iterator results (Google). Prefer pattern matching over check-then-unwrap; `expect("reason")` over `unwrap()`; assertions carry context.

## Performance

- Optimize throughput and hot paths; profile/benchmark before changing. Long-running tasks have yield points; use `with_capacity`, reuse allocations, `shrink_to_fit` after building when long-lived; avoid empty cycles (M-THROUGHPUT, M-HOTPATH, M-YIELD-POINTS, M-MEM-REUSE, M-INITIAL-CAPACITY, M-SHRINK-TO-FIT).
- Use `Box<[T]>` / `Box<str>` for immutable owned sequences; avoid needless indirection in nested types; fast hasher where DoS is not a concern; keep telemetry overhead bounded (M-BOX-DST, M-AVOID-INDIRECTION, M-FAST-HASHER, M-LOG-OVERHEAD).

## Macros

- Macros are a last resort: regular functions/types/traits/modules first, then `macro_rules!`, then code generation, then proc macros (M-MACRO-LAST-RESORT, M-EXAMPLE-OVER-PROC). Macros must not rewrite signatures, change item kind, change async-ness, hide public items, or invent public types (M-MACROS-DONT-LIE, M-PROC-IMPLIED-ITEMS).
- Proc macro layout: `foo` re-exports, `foo_proc` facade (`proc-macro = true`), `foo_proc_impl` plain library with tests (`insta` snapshots, `trybuild` UI tests); companion macro crates pinned exactly `=x.y.z`; third-party paths re-exported via `#[doc(hidden)] pub mod __private`; macros assume the main crate path (M-MACRO-MAIN-CRATE, M-MACRO-VERSION-PIN, M-MACRO-HELPERS, M-PROC-IMPL).

## Project layout, documentation, tests

- Common settings come from the workspace root `Cargo.toml`; list and version every crate; keep crates as flat siblings (`crates/*`); members inherit package fields and `[lints] workspace = true` (M-CARGO-WORKSPACE, M-CRATES-IN-WORKSPACE, M-CRATES-FLAT-FOLDER).
- New crates target the latest edition (2024); MSRV is declared, deliberately chosen, and CI-tested (M-LATEST-EDITION, M-MSRV).
- Docs: first sentence one short line; comprehensive module docs; canonical sections (`# Panics`, `# Safety`, `# Errors`, examples); `#[doc(inline)]` on re-exports; examples are tested; Markdown; don't restate the signature or Rust basics; comments state invariants and why, not history (M-FIRST-DOC-SENTENCE, M-MODULE-DOCS, M-CANONICAL-DOCS, M-DOC-INLINE).
- Tests assert behavior, not implementation; cover error paths; integration tests under `tests/`; doc examples compile; property/fuzz tests for parsers; Miri for unsafe; no tautological tests (M-TAUTOLOGICAL-TESTS).
- Design for AI and humans: one path per item, predictable names, self-contained artifacts, no meta-design documentation, no literal port of C++/Java/C#/Python idioms (M-DESIGN-FOR-AI, M-SINGLE-ITEM-PATH, M-NO-META-DESIGN-DOCUMENTATION, M-RUST-SHAPED).

## FFI

- Dynamic library boundaries share only portable `#[repr(C)]` data with no statics, thread-locals, `TypeId`, or Rust-owned allocations; `-sys` crates import C, `-ffi` crates export C; the FFI crate only translates and business logic lives in a core crate (M-ISOLATE-DLL-STATE, M-FFI-TRANSLATES, M-FFI-NAMING).
- Edition 2024 syntax: `#[unsafe(no_mangle)]`, `#[unsafe(export_name = "...")]`, `#[unsafe(link_section = "...")]`, `unsafe extern "C" { ... }`.

## Review checklist

- Types: invalid states unrepresentable? correlated bools that should be an enum? newtypes validate their invariant? no `pub` fields that bypass validation?
- Ownership: any clone only to appease the borrow checker? smart pointers or nested generics in public signatures? `&String` / `&Vec<T>` parameters? `impl Into<T>` in app code?
- Errors: library errors canonical and `Error + Display`? app uses one error type? panics only for bugs? any `unwrap()` on external input?
- Unsafe: `SAFETY:` comments, `# Safety` docs, Miri run, isolated crate? unstable features?
- API: additive features? external types leaked? glob exports or prelude? docs with examples, `# Panics`, `# Safety`?
- Project: member `[lints] workspace = true` present? fmt/clippy/test/doc gates clean? MSRV matches `clippy.toml`? new dependencies justified?

## Sources

- Microsoft Pragmatic Rust Guidelines v2026.6 (MIT): https://microsoft.github.io/rust-guidelines/
- Google Rust Style Guide: https://google.github.io/styleguide/rustguide.html
- Rust API Guidelines: https://rust-lang.github.io/api-guidelines/
- Rust Style Guide: https://doc.rust-lang.org/style-guide/
- The Cargo Book (lints, manifest): https://doc.rust-lang.org/cargo/reference/
- Clippy lint documentation: https://rust-lang.github.io/rust-clippy/master/
- rustfmt configuration: https://rust-lang.github.io/rustfmt/
