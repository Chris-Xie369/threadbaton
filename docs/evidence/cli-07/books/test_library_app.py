import json
import subprocess
import sys
import unittest
from pathlib import Path

from library_totals import report


SCRIPT = Path(__file__).resolve().with_name('library_app.py')


class TestLibraryApp(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            capture_output=True,
            encoding='utf-8',
        )

    def test_default_text(self):
        result = self.run_cli('0', '2', '3', '4', '14')
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, '青禾 5 本 375 分\n')

    def test_single_free_book(self):
        result = self.run_cli('2')
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, '青禾 1 本 0 分\n')

    def test_json_output(self):
        for args in (('--json', '3', '15'), ('3', '15', '--json')):
            with self.subTest(args=args):
                result = self.run_cli(*args)
                self.assertEqual(result.returncode, 0)
                self.assertEqual(json.loads(result.stdout), report([3, 15]))
                self.assertTrue(result.stdout.endswith('\n'))

    def test_invalid_arguments(self):
        for args in ((), ('--json',), ('-1',), ('3', '-2'), ('abc',),
                     ('2.5',), ('--json', '-1'), ('--unknown', '3'),
                     ('--j', '3')):
            with self.subTest(args=args):
                result = self.run_cli(*args)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, '')
                self.assertNotIn('Traceback', result.stderr)


if __name__ == '__main__':
    unittest.main()
