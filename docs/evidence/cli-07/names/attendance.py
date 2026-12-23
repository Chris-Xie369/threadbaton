from attendees import normalize


def counts(names):
    totals = {}
    for name in names:
        normalized = normalize(name)
        key = normalized.casefold()
        first_name, count = totals.get(key, (normalized, 0))
        totals[key] = (first_name, count + 1)

    return sorted(totals.values(), key=lambda item: (-item[1], item[0].casefold()))
