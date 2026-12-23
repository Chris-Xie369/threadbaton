import unittest

from library_totals import report


class TestLibraryTotals(unittest.TestCase):
    def test_empty_list(self):
        self.assertEqual(report([]), {'books': 0, 'cents': 0})

    def test_free_books(self):
        self.assertEqual(report([0, 1, 2]), {'books': 3, 'cents': 0})

    def test_mixed_fees(self):
        self.assertEqual(report([0, 2, 3, 4, 14]), {'books': 5, 'cents': 375})

    def test_fee_cap_per_book(self):
        self.assertEqual(report([14, 1000]), {'books': 2, 'cents': 600})

    def test_invalid_days(self):
        for days in (-1, 2.0, '3', None, True, False):
            with self.subTest(days=days):
                with self.assertRaises(ValueError):
                    report([3, days, 4])


if __name__ == '__main__':
    unittest.main()
