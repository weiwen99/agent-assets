# Rust Best Practices Skill

An agent skill for Rust project scaffolding and ongoing development. Distilled from the Microsoft Pragmatic Rust Guidelines v2026.6, Google Rust Style Guide, Rust API Guidelines, Rust Style Guide, and the Cargo / Clippy / rustfmt books (snapshot 2026-12-23).

## What it enforces

- **New projects**: asks library vs application, single crate vs workspace, runtime/HTTP only when relevant, package name; scaffolds edition 2024 with workspace lints, stable rustfmt, Clippy, toolchain pin, and `check.sh` / `fix.sh`.
- **Every change**: `cargo fmt --check`, `cargo clippy --all-targets --all-features -- -D warnings`, tests, and `cargo doc` with `RUSTDOCFLAGS="-D warnings"`.
- **Design**: type-driven APIs, ownership over borrow-checker clones, `Option`/`Result`/panic by contract, canonical library errors, additive features, minimal and isolated `unsafe`, structured logging, macros as a last resort.

## Files

| File | Use |
|---|---|
| `SKILL.md` | Skill entry: new-project questions, definition of done, core rules |
| `references/configuration.md` | Copy-paste `Cargo.toml` lints, `rustfmt.toml`, `clippy.toml`, `rust-toolchain.toml`, `check.sh`, `fix.sh`, CI notes, edition 2024 notes |
| `references/guidelines.md` | Rule catalog with upstream `M-*` / `C-*` IDs, FFI, performance, docs, review checklist, sources |

## Install

```bash
ln -s ~/projects/agent-assets/skills/rust-best-practices ~/.agents/skills/rust-best-practices
ln -s ~/projects/agent-assets/skills/rust-best-practices ~/.claude/skills/rust-best-practices
```

## Example usage

> Create a new Rust CLI project named `logpeek` following the `rust-best-practices` skill.

> Review this crate's public API and error handling against the `rust-best-practices` skill.
