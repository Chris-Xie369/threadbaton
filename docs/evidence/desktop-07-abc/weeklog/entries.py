"""Read and validate Weeklog CSV entries in source order."""

import csv
import re
from datetime import date
from pathlib import Path
from typing import Union


def load_entries(path: Union[str, Path]) -> list[tuple[date, str, int]]:
    entries = []
    with open(path, encoding="utf-8-sig", newline="") as source:
        rows = csv.reader(source, strict=True)
        try:
            if next(rows, None) != ["date", "project", "minutes"]:
                raise ValueError("表头应为 date,project,minutes")
            for row in rows:
                if not row:
                    continue
                line = rows.line_num
                if len(row) != 3:
                    raise ValueError(f"第 {line} 行应有三列")
                day, project, minutes = (field.strip() for field in row)
                if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
                    raise ValueError(f"第 {line} 行日期格式错误")
                try:
                    parsed = date.fromisoformat(day)
                except ValueError as exc:
                    raise ValueError(f"第 {line} 行日期无效") from exc
                if not project:
                    raise ValueError(f"第 {line} 行项目为空")
                if not re.fullmatch(r"[0-9]+", minutes):
                    raise ValueError(f"第 {line} 行分钟格式错误")
                value = int(minutes.lstrip("0") or "0")
                if not 1 <= value <= 1440:
                    raise ValueError(f"第 {line} 行分钟应为 1 到 1440")
                entries.append((parsed, project, value))
        except csv.Error as exc:
            raise ValueError(f"第 {rows.line_num} 行 CSV 格式错误") from exc
    return entries
