"""GitHub Actions annotations that carry text a pull request's author controls.

Commit author names and emails, file names and issue text reach the checks' messages. A newline in one of them
would start a workflow command of its own on the next line (a fake annotation, `::stop-commands::`,
`::add-mask::`). GitHub reads `%25`, `%0D` and `%0A` in a command as `%`, CR and LF, so escaping them keeps every
message on its one line. A property (a file name) also escapes `:` and `,`, which end a property.
"""

from __future__ import annotations


def _data(text: str) -> str:
    return text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def _property(text: str) -> str:
    return _data(text).replace(":", "%3A").replace(",", "%2C")


def plain(text: str) -> str:
    """A line of output that is not an annotation, with the same escaping, so it can never start one."""
    return _data(text)


def error(message: str, file: str | None = None, line: int | None = None) -> str:
    """One `::error` line, with its file and line when given."""
    props = []
    if file is not None:
        props.append(f"file={_property(file)}")
    if line is not None:
        props.append(f"line={int(line)}")
    head = "::error " + ",".join(props) if props else "::error"
    return f"{head}::{_data(message)}"
