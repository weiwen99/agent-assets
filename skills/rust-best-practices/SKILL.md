---
name: rust-best-practices
description: >-
  Rust conventions for new projects and ongoing development: edition 2024,
  workspace lints, rustfmt + Clippy + test gates, type-driven APIs, ownership
  over clone, Result/Option/panic by contract, minimal unsafe, additive features.
  New Rust project: ask library vs application, workspace vs single crate,
  runtime/HTTP only if needed, then package name before writing files.
  Triggers: rust rust-best-practices cargo crate .rs file clippy rustfmt rustc
  new rust project rust conventions rust style guide rust api design rust code review
  tokio axum serde thiserror anyhow async rust unsafe ffi
  Rust 项目 Rust 开发规范 Rust 最佳实践 Rust 编码规范 Rust 代码审查 Rust 风格指南
  Rust 新建项目 新建 Rust 项目 Rust 格式化 lint
tags: [rust, conventions, best-practices]
author: weiwen99
user-invocable: true
---

# Rust Best Practices

Resolve the directory containing this loaded `SKILL.md` as `<skill-directory>`; paths below are under it.

## New project: ask once, then scaffold

Before creating files, ask in one message (defaults stand if the user already answered or says "defaults"):

1. **Library or application?** Default: application binary.
2. **Single crate or workspace?** Default: single crate. Use a workspace when 2+ crates share deps/lints, or a core library + app/FFI shim is planned.
3. **Only if relevant:** async runtime (default `tokio`), HTTP framework (default `axum`), CLI (`clap`), serialization (`serde`). Never add a runtime or web stack to a synchronous tool.
4. **Package name** (kebab-case, e.g. `my-tool`).

Then create the manifest, `rustfmt.toml`, `clippy.toml`, `rust-toolchain.toml`, `check.sh`, `fix.sh`, `README.md`. Copy exact blocks from `<skill-directory>/references/configuration.md`; every workspace member needs `[lints] workspace = true`. Use current stable Rust (query https://blog.rust-lang.org/releases/; 1.100.1 at 2026-12-23); edition 2024 is stable since 1.85.

## Definition of done

```bash
cargo fmt --all --check
cargo clippy --workspace --all-targets --all-features -- -D warnings
cargo test --workspace
RUSTDOCFLAGS="-D warnings" cargo doc --workspace --no-deps
```

- Run `check.sh` before reporting done; after `fix.sh`, run `check.sh` again. Anything not run → say so.
- Never put `#![deny(warnings)]` in source; `-D warnings` lives in CI/`check.sh`.
- Local suppression: `#[expect(clippy::..., reason = "...")]` on the narrowest item; `#[allow]` only in generated code or macro output.
- Libraries: `#![warn(missing_docs)]` at the crate root.

## Core rules

### Types first
- Make invalid states unrepresentable: enum instead of correlated bools, newtypes for IDs/units, private fields + fallible constructors for invariants.
- Constructors: `new`, `try_new`, `with_foo`, `from_foo`. An invariant-bearing newtype validates in a fallible constructor and offers no infallible `From`. Error types read `VerbObjectError` (`ParseBoolError`).
- 4+ optional construction params → builder: `Foo::builder(deps: impl Into<FooDeps>)`, field-named infallible setters, `build() -> Result<Foo, Error>` validates. 4+ params → group into named structs. Constructors are associated functions; receiver-less computation is a free function.
- Parameter order consistent: call-specific first, ubiquitous dependencies last, closures last (≤1 closure).

### Ownership and borrowing
- Prefer unique ownership; `Rc`/`Arc` only for real shared ownership, `RefCell`/`Mutex` only for real interior mutability. Keep smart pointers out of public signatures (`&T` / `&mut T` / `T`).
- Don't `.clone()` to satisfy the borrow checker: try named intermediates, shorter borrow scope, `mem::take`/`replace`, splitting structs, disjoint field borrows. Clone deliberately; comment non-obvious clones.
- Accept general borrowed inputs: `&str` not `&String`, `&[T]` not `&Vec<T>`, `Option<&T>` not `&Option<T>`; `impl AsRef<Path/str/[u8]>` for read-only params (never struct fields); `impl RangeBounds<T>`; library iteration `impl IntoIterator`. Store owned `String`/`PathBuf`.
- Freeze after setup: build with `let mut`, then `let x = x;`.

### Errors
- Contract decides: `Option` when failure is obvious and detail useless; `Result` for recoverable failures the caller must inspect; `panic!` only for bugs/violated invariants.
- Libraries: canonical error type implementing `Display + std::error::Error`, context accessors, `From` impls; use `?`, not repeated `map_err`. Applications: one error type (`anyhow`/`eyre`); don't mix.
- No `unwrap()` on fallible input; pattern-match instead of check-then-unwrap; `expect("why this is a bug")` over `unwrap()`. Panic/assert messages include values and context.
- Never `catch_unwind` for control flow (no-op under `panic = "abort"`). Poisoned locks are fatal; don't ignore poison.

### Public API (libraries)
- Public types and futures are `Send`; public types implement `Debug` (redacted for secrets); readable types implement `Display`; use std traits instead of custom methods when one matches.
- Don't leak third-party types or re-export other crates' items; std types first; no glob re-exports; no `prelude` module.
- Avoid nested generics and smart-pointer wrappers in public APIs; preference concrete types > generics > `dyn Trait`. Features are additive; never disable or alter public items; `std` feature, not `no-std`.
- Accept `impl AsRef<T>`, `impl RangeBounds<T>`, `impl Read`/`Write` (sans-IO); prefer `async fn` over `fn -> impl Future`. `#[non_exhaustive]` on public enums and public-field structs that may grow; `#[must_use]` where ignoring the return is wrong.
- Core behavior inherent, trait impls forward; cheap `Clone` services via `Arc<Inner>`; modules grouped by domain, not by kind; I/O, clocks, env behind injectable cores with test doubles behind `test-util`; public-API tests in `tests/`.

### Unsafe, FFI, macros
- Unsafe only for FFI/platform, novel safe abstractions, or benchmarked hot paths; never to bypass borrow checking, `Send`, or soundness. Unsound safe APIs are never acceptable.
- Every unsafe block has a `// SAFETY:` comment; unsafe fns/traits have `# Safety` docs; isolate unsafe in a small crate; Miri + adversarial tests for new abstractions.
- FFI: `-sys` imports, `-ffi` exports; the FFI crate only translates, logic lives in core; share only portable `#[repr(C)]` data across DLL boundaries. Edition 2024: `#[unsafe(no_mangle)]`, `#[unsafe(export_name = "...")]`, `#[unsafe(link_section = "...")]`, `unsafe extern "C" { ... }`.
- Macros last resort; prefer `macro_rules!` over proc macros; don't rewrite signatures or hide items; proc macro logic in a separate `*_proc_impl` crate with tests; helpers in `#[doc(hidden)] pub mod __private`; companion macro crates pinned `=x.y.z`.

### Applications, logs, tests, docs
- App code favors directness: concrete types, `String`, `Vec`, `&[T]`; no speculative generics or `impl Into<T>` params. Server apps: `mimalloc` global allocator when measured; highest deploy-supported `target-cpu` via `.cargo/config.toml` (apps only).
- Structured `tracing` with message templates and named fields (`component.operation.state`, OTel names); never log secrets/PII; no `println!`/`dbg!` in production library code.
- Docs state invariants and why (no history/plan numbers); first doc sentence one short line; `# Panics` / `# Safety` sections; examples compile.
- Tests assert behavior, not implementation; cover error paths; integration tests in `tests/`; property/fuzz tests for parsers; `cargo test --doc`.

## Reference files

| When you need | Read |
|---|---|
| Copy-paste Cargo lints, rustfmt/clippy/toolchain, check/fix scripts, CI, edition 2024 notes | `<skill-directory>/references/configuration.md` |
| Full rule catalog with M-*/C-* IDs, FFI, performance, docs, review checklist, sources | `<skill-directory>/references/guidelines.md` |

Sources: Microsoft Pragmatic Rust Guidelines v2026.6, Google Rust Style Guide, Rust API Guidelines, Rust Style Guide, Cargo/Clippy/rustfmt docs (checked 2026-12-23).
