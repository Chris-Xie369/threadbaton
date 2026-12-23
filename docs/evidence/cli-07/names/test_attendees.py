import unittest

from attendees import normalize


class NormalizeTests(unittest.TestCase):
    def test_normalize_whitespace(self):
        self.assertEqual(normalize('  Alice\t  Bob\n '), 'Alice Bob')
        self.assertEqual(normalize('\u3000张  三\u3000'), '张 三')

    def test_preserve_case_and_punctuation(self):
        self.assertEqual(normalize("  McDonald  O'Neil-Smith! "), "McDonald O'Neil-Smith!")

    def test_reject_empty_names(self):
        for name in ('', '   ', '\t\n', '\u3000'):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    normalize(name)

    def test_reject_non_strings(self):
        for name in (None, 123, False, [], b'Alice'):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    normalize(name)


if __name__ == '__main__':
    unittest.main()
