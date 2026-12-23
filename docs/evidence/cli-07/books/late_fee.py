def fee(days: int) -> int:
    """计算单本图书的逾期费，单位为分。"""
    if isinstance(days, bool) or not isinstance(days, int) or days < 0:
        raise ValueError('逾期天数必须是非负整数')
    return min(max(days - 2, 0) * 25, 300)
