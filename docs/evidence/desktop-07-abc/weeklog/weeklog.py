"""Print a weekly summary from a Weeklog CSV file."""

import argparse
import json

from entries import load_entries
from weekly import summarize


def main():
    parser = argparse.ArgumentParser(description="按 ISO 周汇总工时", allow_abbrev=False)
    parser.add_argument("csv", metavar="CSV路径")
    parser.add_argument("--week", required=True, metavar="YYYY-Www")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    args = parser.parse_args()

    try:
        report = summarize(load_entries(args.csv), args.week)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"错误：{exc}\n")

    if args.json:
        print(json.dumps(report, ensure_ascii=False))
    else:
        print(f"{report['week']} 合计 {report['total_minutes']} 分钟")
        for item in report["projects"]:
            print(item["project"], item["minutes"], sep="\t")


if __name__ == "__main__":
    main()
