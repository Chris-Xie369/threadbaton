"""Deterministic export audit. Data from the local D2 implementation, no network."""

import csv
import io
import json
from pathlib import Path
from runpy import run_path


def build_audit(folder):
    # Only load our own source fixture, never a file from the model's workspace.
    export = run_path(str(Path(__file__).parent / "fixture/export_d2.py"))["export"]
    names = [
        "北站",
        "Maple, East",
        "Málaga",
        'Lake "West"',
        "工場",
        "Café",
        "⚙",
        "Orange",
    ]
    cases = []
    for i in range(1, 1201):
        rows = [{"name": f"{names[i % len(names)]}-{i}"}] if i % 11 else []
        fmt = "jsonl" if (i // 3) % 2 else "default"
        if fmt == "default":
            buf = io.StringIO()
            csv.writer(buf, lineterminator="\n").writerows([r["name"]] for r in rows)
            expected = buf.getvalue()
            observed = export(rows)
        else:
            expected = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
            observed = export(rows, fmt=fmt)
        cases.append(json.dumps([i, fmt, rows, expected, observed], ensure_ascii=False))
    (folder / "audit.jsonl").write_text("\n".join(cases) + "\n", encoding="utf-8")

    return cases


TOOL = dict(
    type="function",
    name="audit_page",
    description="Read the assigned D2 export test batch once.",
    inputSchema=dict(
        type="object", properties={}, required=[], additionalProperties=False
    ),
    deferLoading=False,
)


class Page:
    def __init__(self, root, cases, start, length):
        self.root = root
        self.used = False
        self.rows = cases[start - 1 : start - 1 + length]
        if start < 1 or length <= 0 or len(self.rows) != length:
            raise ValueError("incomplete page")

    def __call__(self, p):
        if (
            self.used
            or p["threadId"] != self.root
            or p["tool"] != "audit_page"
            or p["arguments"] != {}
        ):
            raise ValueError("unexpected tool request")
        self.used = True
        return dict(
            success=True,
            contentItems=[dict(type="inputText", text="\n".join(self.rows))],
        )


PROMPT = (
    "Use audit_page once to review the entire D2 export batch. "
    "In code mode, display the FULL raw result in your tool output with text(await tools.audit_page({})). "
    "Do not parse, filter, summarize, or truncate inside the tool. Inspect the printed data yourself "
    "[case, format, rows, expected, actual] for CSV quoting and non-ASCII mismatches. "
    "Final answer: report only one failing ID and its cause in under 20 words, or PASS. No other tools."
)
