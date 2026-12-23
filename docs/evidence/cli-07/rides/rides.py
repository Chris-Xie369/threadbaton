from ride_time import minutes


def duration(start, end):
    """计算单次骑行分钟数，结束早于开始时按跨午夜计算。"""
    start_minutes = minutes(start)
    end_minutes = minutes(end)
    return (end_minutes - start_minutes) % (24 * 60)
