import re


def minutes(text):
    """将严格的 24 小时制 HH:MM 字符串转换为当天的分钟数。"""
    if not isinstance(text, str) or not re.fullmatch(
        r'(?:[01][0-9]|2[0-3]):[0-5][0-9]', text
    ):
        raise ValueError('时间必须为 00:00 至 23:59 的 ASCII HH:MM 字符串')
    return int(text[:2]) * 60 + int(text[3:])
