import unittest

from rides import duration


class DurationTests(unittest.TestCase):
    def test_same_day(self):
        self.assertEqual(duration('08:15', '09:00'), 45)
        self.assertEqual(duration('12:30', '14:05'), 95)
        self.assertEqual(duration('00:00', '23:59'), 1439)

    def test_cross_midnight(self):
        self.assertEqual(duration('23:50', '00:20'), 30)
        self.assertEqual(duration('23:59', '00:00'), 1)
        self.assertEqual(duration('10:01', '10:00'), 1439)

    def test_same_time(self):
        self.assertEqual(duration('00:00', '00:00'), 0)
        self.assertEqual(duration('12:30', '12:30'), 0)

    def test_invalid_time(self):
        for value in ('24:00', '12:60', '8:05', '０８:０５', '', None, 123):
            with self.subTest(value=value, position='start'):
                with self.assertRaises(ValueError):
                    duration(value, '09:00')
            with self.subTest(value=value, position='end'):
                with self.assertRaises(ValueError):
                    duration('08:00', value)


if __name__ == '__main__':
    unittest.main()
