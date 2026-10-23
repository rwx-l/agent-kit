#!/usr/bin/env python3
"""
Deterministic JWT-weakness trigger (project-agnostic).

A mini-oracle for the JWT algorithm-confusion family — the residue that the LLM
missed across single-agent, multi-agent union, and scripts runs despite having
the detection pattern loaded. Where the model overlooks verbatim-matching code,
a grep cannot. This flags two patterns precisely:

  1. `algorithms: [... 'none' ...]`  — JWT verify accepting the 'none' algorithm
  2. `jwt.decode(...)`               — decode without signature verification
                                        (unverified payload, esp. used for auth)

Output: file:line + matched text + candidate class, for the model to confirm.
Deterministic — same input, same output, cannot "forget" a match.

Usage:
  python3 jwt_check.py <source_root>
"""

import os
import re
import sys

# 'none' (single/double quoted) appearing inside an algorithms list/option.
ALG_NONE = re.compile(r"algorithms?\s*[:=]\s*\[[^\]]*['\"]none['\"]", re.IGNORECASE)
# bare 'none'/"none" near an alg keyword on the same line (catches non-array forms)
ALG_NONE_LOOSE = re.compile(r"alg\w*\s*[:=].*['\"]none['\"]", re.IGNORECASE)
# jwt.decode( — decode call; only unsafe when it lacks a key or disables verification
JWT_DECODE = re.compile(r"\bjwt\s*\.\s*decode\s*\(", re.IGNORECASE)
# verify_signature: false style (key may be quoted, e.g. "verify_signature": False)
NO_VERIFY = re.compile(r"verify[_a-z]*['\"]?\s*[:=]\s*(false|False|0)\b")

EXTS = (".ts", ".tsx", ".js", ".jsx", ".py", ".php", ".java", ".go", ".rb")


def decode_args(line, open_paren_idx):
    """Best-effort split of the top-level args inside jwt.decode(...) on one line.

    Stops at the matching ')' if it closes on this line, otherwise at EOL.
    Bracket-aware so commas inside [...]/{...}/(...) don't split arguments.
    """
    depth = 0
    args, cur = [], []
    for ch in line[open_paren_idx:]:
        if ch in "([{":
            depth += 1
            if depth == 1 and ch == "(":
                continue  # skip the opening decode paren
            cur.append(ch)
        elif ch in ")]}":
            depth -= 1
            if depth == 0:
                break
            cur.append(ch)
        elif ch == "," and depth == 1:
            args.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    tail = "".join(cur).strip()
    if tail:
        args.append(tail)
    return args


def scan_file(path):
    findings = []
    try:
        with open(path, errors="ignore") as f:
            lines = f.readlines()
    except OSError:
        return findings
    for i, line in enumerate(lines, 1):
        if ALG_NONE.search(line) or ALG_NONE_LOOSE.search(line):
            findings.append((i, line.strip(), "jwt_misconfiguration (alg:none accepted)"))
        m = JWT_DECODE.search(line)
        # Only a candidate when the decode call has no key argument (single arg)
        # and does not explicitly disable verification (that case is caught by
        # NO_VERIFY below). `jwt.decode(token, key, algorithms=[...])` is the
        # correct PyJWT/jose form and must NOT be flagged.
        if m and not NO_VERIFY.search(line):
            args = decode_args(line, m.end() - 1)
            if len(args) <= 1:
                findings.append((i, line.strip(), "jwt_misconfiguration (decode without key/verification)"))
        if NO_VERIFY.search(line):
            findings.append((i, line.strip(), "jwt_misconfiguration (signature verification disabled)"))
    return findings


def main():
    if len(sys.argv) < 2:
        sys.exit("Usage: python3 jwt_check.py <source_root>")
    root = sys.argv[1]
    total = 0
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ("node_modules", "vendor", ".git", "dist", "build")]
        for fn in sorted(files):
            if fn.endswith(EXTS):
                path = os.path.join(dirpath, fn)
                hits = scan_file(path)
                for line_no, text, cls in hits:
                    rel = os.path.relpath(path, root)
                    print(f"{rel}:{line_no}  [{cls}]")
                    print(f"    {text}")
                    total += 1
    print("-" * 56)
    print(f"{total} JWT-weakness candidate(s). Each is a candidate — confirm by "
          f"reading the handler (is the token used for an auth/trust decision?).")


if __name__ == "__main__":
    main()
