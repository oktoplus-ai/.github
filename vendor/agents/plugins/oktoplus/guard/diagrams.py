"""Finds diagrams drawn in ASCII or box-drawing art in Markdown, where diagrams are Mermaid or D2.

One rule for every OktoPlus repository, read from rules/diagrams.json. The guard refuses such art as it is written,
and each repository's CI runs this module over its Markdown files:

    python3 <agents>/guard/diagrams.py            # every Markdown file git knows, from the repository root
    python3 <agents>/guard/diagrams.py a.md b.md  # only these files

A fenced code block that is not ```mermaid or ```d2 counts as a diagram when it holds a box corner or junction, an
arrow glyph, an ASCII arrow (──>, --->, <---, ==>, and --> or <-- between boxes or words), a +---+ box edge, or a box
drawn with pipes under a ----- edge. A plain directory tree (├── └── │ listing files, no arrows) is allowed. Outside
fenced blocks, where an indented block or a bare drawing would otherwise slip through, a line counts when it has a
box corner, a ─ line ending in an arrow, a +---+ edge, a long ASCII arrow (---> or ==>), or --> and <-- against a |
or ] box. Inline code spans are skipped there, so a doc may quote Mermaid's syntax, and prose arrows such as
"`/v1/assistant/*` → the assistant" and HTML comments are fine. Exit 1 with one `::error` line per diagram.

Standard library only, Python 3.9 or later.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

RULES = Path(__file__).resolve().parent.parent / "rules"  # never from the environment
_rules = json.loads((RULES / "diagrams.json").read_text(encoding="utf-8"))

DIAGRAM_LANGUAGES = set(_rules["languages"])
BOX = _rules["box"]
ARROW_GLYPHS = _rules["arrows"]
IN_BLOCK = re.compile("|".join([f"[{re.escape(BOX + ARROW_GLYPHS)}]", *_rules["inBlock"]]))
OUTSIDE_BLOCK = re.compile("|".join([f"[{re.escape(BOX)}]", *_rules["outsideBlock"]]))
CODE_SPAN = re.compile(r"(`+)[^`].*?\1")
EDGE = re.compile(r"^\s*[-_]{3,}\s*$")  # the top or bottom edge of a box drawn with pipes
PIPE_ROW = re.compile(r"^\s*\|.*\|\s*$")
ANY_BOX_CHAR = re.compile("[\u2500-\u257f]")  # keeps a drawing's │ lines in the same report
OPEN_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})\s*([^\s`]*)")
MARKDOWN = (".md", ".mdx", ".markdown")


def problems(text: str) -> list[tuple[int, str]]:
    """The (line number, reason) of every ASCII diagram in a Markdown text."""
    found: list[tuple[int, str]] = []
    fence = ""  # the opening fence of the block we are in, or "" outside one
    language = ""
    start = 0
    before = ""  # the previous line inside the block
    flagged = False
    previous_art = False  # the line before, outside a block, was art: one report per drawing
    for number, line in enumerate(text.splitlines(), 1):
        if not fence:
            opening = OPEN_FENCE.match(line)
            if opening and opening.group(1)[0] == "`" and "`" in line.strip()[len(opening.group(1)):]:
                opening = None  # CommonMark: a backtick fence's info string has no backtick, so this is inline code
            art = not opening and bool(OUTSIDE_BLOCK.search(CODE_SPAN.sub("", line)))
            if opening:
                fence, language, start, flagged = opening.group(1), opening.group(2).lower(), number, False
                before = ""
            elif art and not previous_art:
                found.append((number, "box-drawing or arrow art outside a code block"))
            previous_art = art or (previous_art and bool(ANY_BOX_CHAR.search(line)))
            continue
        stripped = line.strip()
        if stripped.startswith(fence[0] * len(fence)) and set(stripped) == {fence[0]}:
            fence = ""
            continue
        pipe_box = (EDGE.match(before) and PIPE_ROW.match(line)) or (PIPE_ROW.match(before) and EDGE.match(line))
        before = line
        if language not in DIAGRAM_LANGUAGES and not flagged and (IN_BLOCK.search(line) or pipe_box):
            label = f"```{language}" if language else "an unlabelled code block"
            found.append((start, f"diagram drawn in {label}"))
            flagged = True
    return found


def markdown_files(root: Path) -> list[str]:
    out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "*.md"], cwd=root,
                         check=True, capture_output=True, text=True).stdout
    return sorted(set(out.split()))


def main(argv: list[str]) -> int:
    root = Path.cwd()
    files = argv or markdown_files(root)
    count = 0
    for name in files:
        path = root / name
        if not path.is_file():
            continue
        for line, reason in problems(path.read_text(encoding="utf-8")):
            print(f"::error file={name},line={line}::{reason}. Draw it in a ```mermaid block "
                  "(or link the D2 diagram) instead of ASCII art.")
            count += 1
    if count:
        print(f"{count} ASCII diagram(s) found. Diagrams are Mermaid or D2, never ASCII art.")
        return 1
    print(f"No ASCII diagrams in {len(files)} Markdown files.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
