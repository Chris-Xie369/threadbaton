import unittest

from attendance import counts


class CountsTests(unittest.TestCase):
    def test_merge_and_preserve_first_normalized_spelling(self):
        names = ['  Alice\t Bob ', 'alice bob', 'ALICE  BOB']
        self.assertEqual(counts(names), [('Alice Bob', 3)])

    def test_unicode_casefold(self):
        self.assertEqual(counts(['Straße', 'STRASSE']), [('Straße', 2)])

    def test_sort_by_count_then_casefolded_name(self):
        names = ['Bob', 'alice', 'Zoe', 'zoe', 'BOB', 'ALICE', 'ZOE', 'Aaron']
        self.assertEqual(
            counts(names),
            [('Zoe', 3), ('alice', 2), ('Bob', 2), ('Aaron', 1)],
        )

    def test_empty_input(self):
        self.assertEqual(counts([]), [])

    def test_reject_invalid_names(self):
        for name in ('', '  ', '\t\n', '\u3000', None, 123, False, [], b'Alice'):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    counts(['Alice', name])


if __name__ == '__main__':
    unittest.main()
