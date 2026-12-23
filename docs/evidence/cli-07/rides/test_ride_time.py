import unittest

from ride_time import minutes


class MinutesTests(unittest.TestCase):
    def test_valid_times(self):
        self.assertEqual(minutes('01:05'), 65)
        self.assertEqual(minutes('12:30'), 750)
        self.assertEqual(minutes('20:15'), 1215)

    def test_boundaries(self):
        self.assertEqual(minutes('00:00'), 0)
        self.assertEqual(minutes('23:59'), 1439)

    def test_out_of_range(self):
        for text in ('24:00', '23:60', '99:99', '12:99'):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    minutes(text)

    def test_invalid_format(self):
        for text in ('', '1:05', '01:5', '0105', '01-05', ' 01:05',
                     '01:05 ', '01:05\n', '01:05\r\n', '０１:０５',
                     '٠١:٠٥', '01：05', 'ab:cd'):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    minutes(text)

    def test_non_strings(self):
        for value in (None, 0, 12.5, True, b'01:05', [], {}):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    minutes(value)


if __name__ == '__main__':
    unittest.main()
