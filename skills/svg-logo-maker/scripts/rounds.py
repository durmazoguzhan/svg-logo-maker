"""What every elimination round shares: options under labels that never change, and the sheet they are shown on.

A round lives in one folder as round.json. Each option keeps its label for good: a dropped option is marked, never
deleted, so "drop H J" after "add" still means the same H and J the person saw, and a new option takes the next free
label. The lettering round labels with letters (A, B, ... Z, AA), the others with numbers; a variant of a numbered
option takes the number and the next letter ("26a", "26b"), as the person reads it on the sheet.

Nothing here ranks or recommends: the order on a sheet is the order the options were added.
"""
from __future__ import annotations

import html
import json
import string
from pathlib import Path

SCHEMA = 1


def die(tool: str, msg: str) -> None:
    raise SystemExit(f"{tool}: {msg}")


def letter_label(n: int) -> str:
    """0 -> A, 25 -> Z, 26 -> AA."""
    out = ""
    n += 1
    while n:
        n, r = divmod(n - 1, 26)
        out = string.ascii_uppercase[r] + out
    return out


class Round:
    """round.json: {"schema": 1, "labels": "letters"|"numbers", "base": {...}, "options": {label: spec},
    "order": [labels], "dropped": [labels], "picked": label or null}."""

    def __init__(self, folder: Path, labels: str, tool: str):
        self.folder, self.tool = Path(folder), tool
        self.file = self.folder / "round.json"
        if self.file.exists():
            self.data = json.loads(self.file.read_text(encoding="utf-8"))
            if self.data.get("labels") != labels:
                die(tool, f"{self.file} is a round labelled with {self.data.get('labels')}, not {labels}; "
                          "is it another round's folder?")
        else:
            self.data = {"schema": SCHEMA, "labels": labels, "base": {}, "options": {}, "order": [], "dropped": [],
                         "picked": None}

    # ------------------------------------------------------------ state
    @property
    def base(self) -> dict:
        return self.data["base"]

    def save(self) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        self.file.write_text(json.dumps(self.data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def next_label(self, of: str | None = None) -> str:
        taken = set(self.data["order"])
        if of is not None and self.data["labels"] == "numbers":
            if of not in taken:
                die(self.tool, f"there is no {of} to make a variant of; the round has {', '.join(self.data['order'])}")
            root = of.rstrip(string.ascii_lowercase) or of
            for c in string.ascii_lowercase:
                if root + c not in taken:
                    return root + c
            die(self.tool, f"{root} has 26 variants already")
        if self.data["labels"] == "letters":
            n = 0
            while letter_label(n) in taken:
                n += 1
            return letter_label(n)
        nums = [int(x.rstrip(string.ascii_lowercase)) for x in taken if x.rstrip(string.ascii_lowercase).isdigit()]
        return str(max(nums, default=0) + 1)

    def add(self, spec: dict, of: str | None = None) -> str:
        label = self.next_label(of)
        if of is not None:
            spec = {**spec, "of": of}
        self.data["options"][label] = spec
        self.data["order"].append(label)
        return label

    def known(self, labels: list[str]) -> list[str]:
        """The labels as written in round.json: letters are matched without case ("h" is H)."""
        order = self.data["order"]
        by_case = {x.upper(): x for x in order} if self.data["labels"] == "letters" else {x: x for x in order}
        out = []
        for raw in labels:
            key = raw.strip().upper() if self.data["labels"] == "letters" else raw.strip()
            if key not in by_case:
                die(self.tool, f"there is no {raw} in this round; it has {', '.join(order) or 'nothing yet'}")
            out.append(by_case[key])
        return out

    def drop(self, labels: list[str]) -> list[str]:
        found = self.known(labels)
        for x in found:
            if x not in self.data["dropped"]:
                self.data["dropped"].append(x)
        return found

    def pick(self, label: str) -> str:
        (label,) = self.known([label])
        if label in self.data["dropped"]:
            self.data["dropped"].remove(label)
        self.data["picked"] = label
        for x in self.data["order"]:
            if x != label and x not in self.data["dropped"]:
                self.data["dropped"].append(x)
        return label

    def live(self, only: list[str] | None = None) -> list[tuple[str, dict]]:
        """The options still in, in the order they were added; `only` narrows to these labels, dropped or not."""
        if only:
            return [(x, self.data["options"][x]) for x in self.known(only)]
        return [(x, self.data["options"][x]) for x in self.data["order"] if x not in self.data["dropped"]]

    def describe(self) -> str:
        lines = []
        for x in self.data["order"]:
            state = "picked" if x == self.data["picked"] else ("dropped" if x in self.data["dropped"] else "in")
            note = self.data["options"][x].get("note") or ""
            lines.append(f"  {x:>4}  {state:8} {note}")
        return "\n".join(lines) or "  (empty)"


# ---------------------------------------------------------------- the sheet

SHEET_CSS = """*{box-sizing:border-box;margin:0}body{padding:32px;background:#E4E3DF;color:#15181B;
font:16px "Helvetica Neue","Segoe UI","Noto Sans","Liberation Sans",Arial,sans-serif}
.opt{margin-bottom:22px}.k{display:flex;align-items:baseline;gap:10px;margin:0 4px 8px}
.k b{font-size:28px;font-weight:800;line-height:1}.k span{color:#4A525C}
.row{display:grid;gap:10px}.c{border-radius:8px;background:#FFF;display:flex;align-items:center;justify-content:center;
overflow:hidden}.c.small{gap:22px}.h{font-weight:700;font-size:15px;padding:0 4px 6px;color:#4A525C}
svg{display:block;flex:none}"""


def caption(label: str, note: str) -> str:
    return f'<div class="k"><b>{html.escape(label)}</b><span>{html.escape(note)}</span></div>'
