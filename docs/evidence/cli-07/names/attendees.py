def normalize(name):
    if not isinstance(name, str):
        raise ValueError('姓名必须是字符串')

    result = ' '.join(name.split())
    if not result:
        raise ValueError('姓名不能为空')
    return result
