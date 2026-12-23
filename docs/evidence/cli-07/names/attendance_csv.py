import csv
from io import StringIO

from attendance import counts


def render(names):
    output = StringIO(newline='')
    writer = csv.writer(output, lineterminator='\n', quoting=csv.QUOTE_MINIMAL)
    writer.writerow(['次数', '姓名'])
    for name, count in counts(names):
        writer.writerow([count, name])
    return output.getvalue()
