import unittest

from late_fee import fee


class TestLateFee(unittest.TestCase):
    def test_free_days(self):
        for days in (0, 1, 2):
            with self.subTest(days=days):
                self.assertEqual(fee(days), 0)

    def test_daily_fee(self):
        self.assertEqual(fee(3), 25)
        self.assertEqual(fee(4), 50)
        self.assertEqual(fee(13), 275)
        self.assertIs(type(fee(3)), int)

    def test_fee_cap(self):
        for days in (14, 15, 1000):
            with self.subTest(days=days):
                self.assertEqual(fee(days), 300)

    def test_invalid_days(self):
        for days in (-1, -100, 2.0, 3.5, '3', None, True, False):
            with self.subTest(days=days):
                with self.assertRaises(ValueError):
                    fee(days)


if __name__ == '__main__':
    unittest.main()
