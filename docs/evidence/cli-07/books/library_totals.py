from late_fee import fee


def report(days_list: list[int]) -> dict[str, int]:
    """统计图书总数和逾期费总额，费用单位为分。"""
    return {
        'books': len(days_list),
        'cents': sum(fee(days) for days in days_list),
    }
