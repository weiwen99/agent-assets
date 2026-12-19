"""Check Org inline spacing, optionally inserting missing outside spaces."""

from __future__ import annotations

import argparse
import io
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
from typing import NamedTuple
import unicodedata


class Finding(NamedTuple):
    line: int
    column: int
    rule: str
    insert_at: int | None = None


PREFIX = re.compile(r"(?:\*+|[ \t]*[-+*]|[ \t]*\d+[.)])(?:[ \t]+|$)")
BLOCK = re.compile(r"#\+begin_(src|example)(?:\s|$)", re.I)
FIXED_WIDTH = re.compile(r"[ \t]*:(?:[ \t]|$)")
TABLE_RULE = re.compile(r"[ \t]*\|-+(?:[+|]-+)*\|?[ \t]*")
MARKS = "=~*/_+"
FOLLOWING_GLUED_EMPHASIS = re.compile(r"[^\W\d_]+([/~_+])[^\W\d_]+\1(?![\w./])")
NEXT_FIELD = re.compile(r"(?:[,;，；、&]\s*|\s)[\w.-]+$")
PAIR_BREAK = re.compile(r"[\s,.;:!?，。；：！？、()（）|]|$")
SPAN_BREAK = re.compile(r"\[\[|://|[|~`$\\]")
CHAIN_STOP = re.compile(SPAN_BREAK.pattern + r"|[。！？]")
# Only recognize complete tokens. A second equals sign, a trailing operator,
# etc. must still reach the ambiguous-pair check below.
LITERAL = re.compile(
    r"(?:[a-z][a-z0-9+.-]*://|mailto:|file:|(?:~|\.\.?)\/)[^\s，。；！？）]+"
    r"|[a-z0-9_]+[ \t]+[=+*/-][ \t]+[a-z0-9_]+(?:[ \t]+[+*/-][ \t]+[a-z0-9_]+)*"
    r"|(?:[a-z0-9.]+(?:[_+/-][a-z0-9.]+)+|[a-z0-9_]+=[a-z0-9_.-]+)"
    r"(?=$|[\s,;:!?，。；：！？）])", re.I | re.ASCII
)
MONEY = re.compile(r"\$\d+(?:[.,]\d+)*(?=[\s元,.;:!?，。；：！？、)）]|$)")
MATH = {"$$": "$$", "$": "$", r"\(": r"\)", r"\[": r"\]"}


def closing(line, delimiter, start):
    """Find a literal closing delimiter, respecting backslash escapes."""
    i = start
    while i < len(line):
        if line.startswith(delimiter, i):
            return i
        i += 2 if line[i] == "\\" else 1
    return -1


def field_list_end(body, first_close):
    """Protect a value followed by another key, even if the value is punctuation."""
    end = first_close
    while True:
        start = end + 1
        following = closing(body, "=", start)
        if following < 0 or SPAN_BREAK.search(body, start, following):
            # Leave other spans to the main scanner, keeping any known fields.
            return end if end > first_close else None
        value = body[start:following]
        # Empty values are possible; a separator without a key still
        # separates independent markers.
        if NEXT_FIELD.search(value):
            end = following
            continue
        if end > first_close:
            return following
        if (len(value) >= 2 and unicodedata.category(value[0]) == "Ps"
                and unicodedata.category(value[-1]) == "Pe"):
            return following
        return None


def assignment_end(body, start, first_close):
    # A field list sets a lower bound, not necessarily the end of the literal.
    end = field_list_end(body, first_close) or first_close
    group_start = start
    before_group = group_end = None
    while not PAIR_BREAK.match(body, end + 1):
        # A lone bracket or quote may itself be a field value. Only separate
        # a group with enclosing punctuation on both sides of its markers.
        if group_start and end > first_close and end > group_start:
            sides = unicodedata.category(body[group_start - 1]), unicodedata.category(body[end + 1])
            if sides in {("Ps", "Pe"), ("Pi", "Pf")}:
                group_end = end
        following = closing(body, "=", end + 1)
        # Failed lookahead cannot disprove a chain already found.
        if following == -1 or PAIR_BREAK.match(body, following - 1):
            break
        if CHAIN_STOP.search(body, end + 1, following):
            break
        single_value = end > first_close and following == end + 2
        if not single_value and unicodedata.category(body[following - 1]) in {"Ps", "Pi"}:
            if group_end is not None:
                break
            before_group, group_start = end, following
        end = following
    if group_end is not None:
        end = before_group if before_group is not None else group_end
    return end if end > first_close else None


def pair_issue(body, i, j):
    mark = body[i]
    inside = body[i + 1:j]
    before = body[i - 1:i] if i else ""
    after = body[j + 1:j + 2]
    if not inside:
        return "ambiguous-pair"
    if inside.count("[[") != inside.count("]]") or inside.count("`") % 2:
        return "possible-overlap"
    if "://" in inside and (not LITERAL.fullmatch(inside) or after.isalnum()):
        return "possible-overlap"
    if inside != inside.strip():
        if inside[-1].isspace() and after.isalnum():
            return "possible-overlap"
        return "inner-space"
    if mark not in "=~" and any(c in MARKS + "`$[\\" for c in inside):
        return "nested-or-crossing"
    if mark == "/" and (after.isalnum() or after in {"/", "."}):
        return "possible-path"
    if before.isalnum() and after.isalnum():
        if mark == "+":
            return "possible-formula"
        if mark == "*" and (inside.isdigit() or not FOLLOWING_GLUED_EMPHASIS.match(body, j + 1)):
            return "possible-formula"
        # Between words an expression can also be a chained equation.
        if mark == "=" and re.search(r"[^\w ]", inside):
            return "possible-formula"
    for c in before + after:
        if c in MARKS + "`$\\-" or c.isdigit() or (c.isascii() and c.isalpha()):
            return "ambiguous-pair"
    return None


def scan_line(body, number, line_offset, pending):
    """Consume from the left, carrying a link or formula across lines."""
    issues = []
    prefix = PREFIX.match(body)
    i = prefix.end() if prefix and not pending else 0
    while i < len(body):
        if pending:
            delimiter, opening = pending
            j = closing(body, delimiter, i)
            if j == -1:
                break
            pending = None
            i = j + len(delimiter)
            if delimiter != "]]":
                issues.append(opening._replace(rule="possible-formula"))
            continue
        if body.startswith("[[", i):
            pending = "]]", Finding(number, i + 1, "unclosed-link")
            i += 2
            continue
        if body.startswith("**", i) or body[i] == "`":
            width = 1
            while body.startswith(body[i], i + width):
                width += 1
            delimiter = body[i] * width
            rule = "markdown-backtick" if body[i] == "`" else "markdown-bold"
            issues.append(Finding(number, i + 1, rule))
            j = closing(body, delimiter, i + width)
            i = len(body) if j == -1 else j + width
            continue
        if body[i] in "\\$":
            opener = body[i:i + 2]
            if body[i] == "$" and opener != "$$":
                amount = MONEY.match(body, i)
                next_dollar = body.find("$", i + 1)
                if amount and (next_dollar < 0 or MONEY.match(body, next_dollar)):
                    i = amount.end()
                    continue
                opener = "$"
            if opener in MATH:
                pending = MATH[opener], Finding(number, i + 1, "unclosed-formula")
                i += len(opener)
            else:
                i += 2
            continue
        if not i or not (body[i - 1].isascii() and body[i - 1].isalnum()):
            literal = LITERAL.match(body, i)
            if literal:
                i = literal.end()
                continue
        if body[i] not in MARKS:
            i += 1
            continue
        j = closing(body, body[i], i + 1)
        if j == -1:
            issues.append(Finding(number, i + 1, "unpaired-marker"))
            i += 1
            continue
        rule = pair_issue(body, i, j)
        if body[i] == "=" and rule in (None, "ambiguous-pair"):
            end = assignment_end(body, i, j)
            if end is not None:
                issues.append(Finding(number, i + 1, "ambiguous-pair"))
                # Across visual breaks keep potential boundary columns for
                # manual inspection, without exposing any write offsets.
                if body[j + 1] in "\v\f\x1c\x1d\x1e\x85\u2028\u2029":
                    for k in range(j, end + 1):
                        if body[k] == "=" and k + 1 < len(body) and body[k + 1] != " ":
                            issues.append(Finding(number, k + 1, "ambiguous-pair"))
                i = end + 1
                continue
        if rule:
            issues.append(Finding(number, i + 1, rule))
            # Resume after a contiguous path, not in the middle of it.
            if rule == "possible-path":
                i = j + 1
                while i < len(body) and (body[i].isalnum() or body[i] in "./_+-"):
                    i += 1
            elif rule == "possible-overlap":
                i += 1  # keep looking for the start of a multi-line link
            else:
                i = j + 1
            continue
        if i and body[i - 1] != " ":
            issues.append(Finding(number, i + 1, "missing-space-before", line_offset + i))
        if j + 1 < len(body) and body[j + 1] != " ":
            issues.append(Finding(number, j + 1, "missing-space-after", line_offset + j + 1))
        i = j + 1
    # A mispaired delimiter can expose apparent markup inside a literal.
    unsafe = {"possible-overlap", "nested-or-crossing", "unpaired-marker"}
    if any(f.rule in unsafe for f in issues):
        issues = [f._replace(insert_at=None) for f in issues]
    return issues, pending


def scan(text: str) -> list[Finding]:
    """Return one-based character locations; insertion offsets are zero-based."""
    issues = []
    pending = block = opening = None
    offset = int(text.startswith("\ufeff"))
    for number, line in enumerate(io.StringIO(text[offset:], newline=""), 1):
        start = offset
        offset += len(line)
        body = line.rstrip("\r\n")
        stripped = body.strip()
        if block:
            if stripped.lower() == "#+end_" + block:
                block = None
            continue
        if stripped.startswith("#+"):
            match = BLOCK.match(stripped)
            if match:
                if pending:
                    issues.append(pending[1])
                    pending = None
                block = match[1].lower()
                opening = Finding(number, body.index("#") + 1, "unclosed-block")
            continue
        if FIXED_WIDTH.match(body) or TABLE_RULE.fullmatch(body):
            continue
        found, pending = scan_line(body, number, start, pending)
        issues.extend(found)
    if pending:
        issues.append(pending[1])
    if block:
        issues.append(opening)
    return issues


def apply_spaces(text, issues):
    parts = []
    last = 0
    for pos in sorted({f.insert_at for f in issues if f.insert_at is not None}):
        parts.append(text[last:pos])
        last = pos
    parts.append(text[last:])
    return " ".join(parts)


def read_file(path: Path, fix: bool):
    if path.suffix != ".org":
        raise ValueError("expected an .org file")
    if fix:
        for parent in path.parents:
            if parent.is_symlink():
                raise ValueError(f"refusing to write through symbolic link: {parent}")
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("expected a regular file, not a link or special file")
    if fix and (not info.st_mode & 0o222 or not os.access(path, os.W_OK)):
        raise ValueError("file is not writable")
    identity = info.st_dev, info.st_ino, info.st_mtime_ns, info.st_ctime_ns
    return path.read_bytes().decode("utf-8"), stat.S_IMODE(info.st_mode), identity


def replace(path, original, updated, mode, identity):
    temp = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    try:
        with temp:
            temp.write(updated.encode("utf-8"))
        os.chmod(temp.name, mode)
        if read_file(path, True) != (original, mode, identity):
            raise OSError("file changed during formatting")
        os.replace(temp.name, path)
        if read_file(path, True)[:2] != (updated, mode):
            raise OSError("replacement verification failed")
    finally:
        Path(temp.name).unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--fix", action="store_true", help="insert safe spaces and recheck")
    parser.add_argument("files", nargs="+", help="Org files, or - for a standalone fragment")
    args = parser.parse_args(argv)
    if "-" in args.files and args.files != ["-"]:
        parser.error("use - alone")
    changed = remaining = 0
    try:
        for name in args.files:
            path = None if name == "-" else Path(name)
            if path is None:
                text = sys.stdin.buffer.read().decode("utf-8")
            else:
                text, mode, identity = read_file(path, args.fix)
            issues = scan(text)
            if args.fix:
                updated = apply_spaces(text, issues)
                if path is None:
                    sys.stdout.buffer.write(updated.encode("utf-8"))
                    sys.stdout.buffer.flush()
                elif updated != text:
                    replace(path, text, updated, mode, identity)
                changed += updated != text
                issues = scan(updated)
            for item in issues[:max(0, 10 - remaining)]:
                print(f"{name}:{item.line}:{item.column}: {item.rule}", file=sys.stderr)
            remaining += len(issues)
    except (OSError, ValueError) as exc:
        print(f"{name}: {exc}", file=sys.stderr)
        return 2
    print(f"checked={len(args.files)} changed={changed} remaining={remaining}", file=sys.stderr)
    return int(bool(remaining))


if __name__ == "__main__":
    sys.exit(main())
