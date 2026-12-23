import unittest

from attendance_csv import render


class RenderTests(unittest.TestCase):
    def test_header_and_sorted_rows(self):
        names = ['Bob', 'alice', 'Zoe', 'zoe', 'BOB', 'ALICE', 'ZOE', 'Aaron']
        self.assertEqual(
            render(names),
            '次数,姓名\n3,Zoe\n2,alice\n2,Bob\n1,Aaron\n',
        )

    def test_normalize_and_merge_names(self):
        names = ['  张\t 三 ', '张 三', 'Straße', 'STRASSE']
        self.assertEqual(render(names), '次数,姓名\n2,Straße\n2,张 三\n')

    def test_minimal_quoting(self):
        names = ['Alice Smith', 'Bob, Jr.', 'Carol "CJ"', 'Doe, "Jane"']
        self.assertEqual(
            render(names),
            '次数,姓名\n'
            '1,Alice Smith\n'
            '1,"Bob, Jr."\n'
            '1,"Carol ""CJ"""\n'
            '1,"Doe, ""Jane"""\n',
        )

    def test_empty_input(self):
        self.assertEqual(render([]), '次数,姓名\n')


if __name__ == '__main__':
    unittest.main()
