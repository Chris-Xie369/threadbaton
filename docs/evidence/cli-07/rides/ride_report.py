from rides import duration


def daily(trips):
    """汇总当日骑行次数和分钟数，累计满 45 分钟即达标。"""
    total = sum(duration(start, end) for start, end in trips)
    status = '已达标' if total >= 45 else '未达标'
    return f'骑行{len(trips)}次，共{total}分钟，{status}'
