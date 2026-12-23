import argparse
import json

from library_totals import report


def main():
    parser = argparse.ArgumentParser(description='青禾图书馆逾期费统计', allow_abbrev=False)
    parser.add_argument('days', nargs='+', type=int, help='每本图书的逾期天数')
    parser.add_argument('--json', action='store_true', help='以 JSON 格式输出')
    args = parser.parse_intermixed_args()

    try:
        totals = report(args.days)
    except ValueError as exc:
        parser.error(str(exc))

    if args.json:
        print(json.dumps(totals))
    else:
        print(f"青禾 {totals['books']} 本 {totals['cents']} 分")


if __name__ == '__main__':
    main()
