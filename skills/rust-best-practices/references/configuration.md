# Rust Project Configuration

Copy-paste settings for a new Rust project (checked 2026-12-23). For rules and rationale, see `guidelines.md` and `SKILL.md`.

## 1. Manifest

Workspace root `Cargo.toml` (2+ crates). Fill in `repository`/`license`; drop what does not apply.

```toml
[workspace]
members = ["crates/*"]
resolver = "3"

[workspace.package]
edition = "2024"
rust-version = "1.85"          # edition 2024 floor; libraries keep a deliberate MSRV
license = "MIT OR Apache-2.0"
repository = "https://github.com/OWNER/REPO"

[workspace.lints.rust]
unsafe_code = "deny"           # opt out locally in FFI/sys crates with a reason
missing_debug_implementations = "warn"
unreachable_pub = "warn"       # libraries; drop for binary-only crates

[workspace.lints.clippy]
all = { level = "warn", priority = -1 }
pedantic = { level = "warn", priority = -1 }
# Start with the noisiest pedantic lints off; tighten deliberately per project.
missing_errors_doc = "allow"
missing_panics_doc = "allow"
module_name_repetitions = "allow"
must_use_candidate = "allow"
similar_names = "allow"
too_many_arguments = "allow"
too_many_lines = "allow"
cast_precision_loss = "allow"
doc_markdown = "allow"
struct_excessive_bools = "allow"
# Restriction lints are opt-in individually; never enable the whole group.
undocumented_unsafe_blocks = "warn"
allow_attributes_without_reason = "warn"
dbg_macro = "warn"
```

Workspace member `crates/<name>/Cargo.toml`; the `[lints] workspace = true` line is required, otherwise the root tables do nothing.

```toml
[package]
name = "my-crate"
version = "0.1.0"
edition.workspace = true
rust-version.workspace = true
license.workspace = true
repository.workspace = true

[lints]
workspace = true

[dependencies]
```

Single-crate project: keep the `[package]` fields explicit (`edition = "2024"`, `rust-version = "1.85"`) and put the lint tables directly as `[lints.rust]` and `[lints.clippy]` (no `[workspace]`, no `[lints] workspace = true`).

Notes:
- `resolver = "3"` is for virtual workspaces; it needs Cargo 1.84+ and matches edition 2024. A single package gets resolver 3 from `edition = "2024"`.
- `pedantic` is opt-in: enabling the group then allowing specific lints works because the group has `priority = -1` and individual settings default to priority 0 (higher wins).
- Cargo's `[lints]` needs Cargo ≥ 1.74; `[lints.cargo]` needs ≥ 1.79. On Cargo ≥ 1.79 you may add optional `unused_dependencies = "warn"` under `[workspace.lints.cargo]` (or use `cargo machete`).
- Application crates may set `rust-version` to current stable instead of 1.85. Libraries: choose an MSRV policy, declare it, and test it in CI.

## 2. Toolchain and tool configs

`rustfmt.toml` — stable keys only:

```toml
edition = "2024"
style_edition = "2024"
```

Stable rustfmt warns and ignores nightly-only options (`imports_granularity`, `group_imports`, `wrap_comments`, `format_code_in_doc_comments`, etc.). Do not copy them into a repo expected to format on stable; if they are required, pin a nightly date for the formatting job only and keep builds on stable.

`clippy.toml`:

```toml
msrv = "1.85"          # keep equal to Cargo rust-version
```

Optional: `disallowed-methods` / `disallowed-types` encode project guardrails (e.g. forbid a blocking call in async code).

`rust-toolchain.toml`:

```toml
[toolchain]
channel = "stable"
components = ["rustfmt", "clippy"]
profile = "minimal"
```

For byte-reproducible CI, replace `"stable"` with an exact release (e.g. `"1.100.1"`). Check the current stable at https://blog.rust-lang.org/releases/.

## 3. Local gates

`check.sh` (copy at repo root, `chmod +x`):

```bash
#!/usr/bin/env bash
set -euo pipefail

cargo fmt --all --check
cargo clippy --workspace --all-targets --all-features -- -D warnings
cargo test --workspace
RUSTDOCFLAGS="-D warnings" cargo doc --workspace --no-deps
```

`fix.sh`:

```bash
#!/usr/bin/env bash
set -euo pipefail

cargo fmt --all
cargo clippy --workspace --all-targets --all-features --fix --allow-dirty --allow-staged
```

Run `check.sh` again after `fix.sh`. `--workspace` works for single-crate projects too.

## 4. CI and optional gates

- CI runs `check.sh`; add a second job on `rust-version` for libraries (MSRV check). Enforce warnings with the command flags above — never `#![deny(warnings)]` in source.
- `cargo deny check` / `cargo audit`: advisories, licenses, sources, banned crates.
- `cargo machete`: unused dependencies.
- `cargo hack check --feature-powerset`: every feature combination compiles (libraries with features).
- `cargo nextest run`: faster test runner.
- `cargo +nightly miri test`: required for crates with unsafe; pin the nightly date.
- `cargo test --doc` and `cargo doc` run under `check.sh` for doc examples and broken links.
- Benchmarks with `criterion` before performance changes; profile first.

## 5. Edition 2024 notes

- Unsafe attributes: write `#[unsafe(no_mangle)]`, `#[unsafe(export_name = "...")]`, `#[unsafe(link_section = "...")]`; foreign blocks are `unsafe extern "C" { ... }`.
- References to `static mut` are deny-by-default; use atomics/locks or raw pointers (`&raw const` / `&raw mut`).
- `gen` is a reserved keyword.
- `if let` temporaries drop at the end of the `if let` (and before the `else`), not at the end of the enclosing scope.
- Match ergonomics: mixing explicit `ref`/`mut` with non-reference patterns when the default binding mode is not "move" is rejected; bind explicitly.
- `macro_rules!` `expr` fragments also match `const` and `_` expressions.
- Prelude adds `Future` and `IntoFuture`; `Box<[T]>` implements `IntoIterator`.
- Cargo's resolver 3 considers `rust-version` when selecting dependency versions.
- `cargo new` creates edition 2024 manifests by default on current toolchains; rustfmt uses `style_edition = "2024"`.
