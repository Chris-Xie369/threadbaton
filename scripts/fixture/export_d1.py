import csv
import io


def export(rows, fmt="csv"):
    if fmt != "csv":
        raise ValueError(fmt)
    stream = io.StringIO()
    csv.writer(stream, lineterminator="\n").writerows([row["name"]] for row in rows)
    return stream.getvalue()
