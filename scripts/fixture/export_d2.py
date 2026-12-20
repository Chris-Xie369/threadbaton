import csv
import io
import json


def export(rows, fmt="jsonl"):
    if fmt == "jsonl":
        return "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    if fmt != "csv":
        raise ValueError(fmt)
    stream = io.StringIO()
    csv.writer(stream, lineterminator="\n").writerows([row["name"]] for row in rows)
    return stream.getvalue()
