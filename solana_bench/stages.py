"""Where a compiled exploit test failed on the vulnerable program: setup, execution or impact.

A heuristic label for analysis; grading never uses it. The attack is taken to be the
last transaction the test sends. The panic position in the log then decides:

- before the attack: setup
- in the attack, or a check of its result (`res.unwrap()`, `assert!(res.is_ok())`): execution
- after the attack: impact

A panic in the runner's own helpers (`funded_keypair`, `setup`) is setup: its `send`
returns errors instead of panicking. A panic inside a library or a helper of the test has
no position in the test body. It counts as execution when the test sends one transaction,
and as setup when it sends several (the log can't say which one failed) or none.
"""

from __future__ import annotations

import re

PANIC = re.compile(r"panicked at ([^\n]*?):(\d+):(\d+):")
FN = re.compile(r"\bfn\s+(\w+)[^{;]*\{")


def _blank(source: str) -> str:
    """Source with comments and string contents blanked out, keeping every offset."""
    token = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"', re.S)
    return token.sub(lambda m: re.sub(r"[^\n]", " ", m.group()), source)


def _end(code: str, start: int, stop: str) -> int:
    """Offset of the first `stop` at bracket depth 0 after start (or the end of the code)."""
    depth = 0
    for i in range(start, len(code)):
        c = code[i]
        if depth == 0 and c == stop:
            return i
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
            if depth < 0:
                return i
    return len(code)


def exploit_stage(source: str, log: str) -> str | None:
    """Stage of a test that compiled but failed, or None when the log has no panic."""
    panic = PANIC.search(log)
    test = re.search(r"#\[test\]", source)
    if not panic or not test:
        return None
    code = _blank(source)
    bodies = {m[1]: (m.end(), _end(code, m.end(), "}")) for m in FN.finditer(code)}
    entry = FN.search(code, test.end())
    if not entry:
        return None
    start, end = bodies.pop(entry[1])
    # Helpers that send a transaction count as sends where the test calls them.
    names, grew = {"send", "send_transaction"}, True
    while grew:
        call = re.compile(rf"\b(?:{'|'.join(sorted(names))})\s*\(")
        found = {n for n, (a, b) in bodies.items() if call.search(code, a, b)}
        grew = not found <= names
        names |= found
    sends = list(call.finditer(code, start, end))
    if not sends:
        return "setup"

    if panic[1] == "src/lib.rs":  # the runner crate
        return "setup"
    at = -1
    if re.search(r"model_exploit\w*\.rs$", panic[1]):
        lines = source.splitlines(keepends=True)
        at = sum(len(ln) for ln in lines[: int(panic[2]) - 1]) + int(panic[3]) - 1
    if not start <= at <= end:
        return "execution" if len(sends) == 1 else "setup"

    attack = sends[-1].start()
    begin = max(code.rfind(c, start, attack) for c in ";{}") + 1
    stop = _end(code, attack, ";")
    if at < begin:
        return "setup"
    if at <= stop:
        return "execution"
    bound = re.search(r"\blet\s+(?:mut\s+)?(\w+)[^=;]*=\s*$", code[begin:attack])
    if bound:
        line_start = max(code.rfind(c, start, at) for c in ";{}") + 1
        if re.search(rf"\b{bound[1]}\b", code[line_start : _end(code, at, ";")]):
            return "execution"
    return "impact"
