import unittest

from ride_report import daily


class DailyTests(unittest.TestCase):
    def test_empty_list(self):
        self.assertEqual(daily([]), '骑行0次，共0分钟，未达标')

    def test_zero_duration(self):
        self.assertEqual(daily([('08:00', '08:00')]), '骑行1次，共0分钟，未达标')

    def test_below_target(self):
        self.assertEqual(daily([('08:00', '08:44')]), '骑行1次，共44分钟，未达标')

    def test_exact_target(self):
        self.assertEqual(daily([('08:00', '08:45')]), '骑行1次，共45分钟，已达标')

    def test_multiple_trips_reach_target(self):
        trips = [('08:00', '08:20'), ('17:00', '17:25')]
        self.assertEqual(daily(trips), '骑行2次，共45分钟，已达标')

    def test_above_target_with_zero_duration(self):
        trips = [('08:00', '08:50'), ('12:00', '12:00')]
        self.assertEqual(daily(trips), '骑行2次，共50分钟，已达标')

    def test_cross_midnight(self):
        trips = [('08:00', '08:10'), ('23:50', '00:20')]
        self.assertEqual(daily(trips), '骑行2次，共40分钟，未达标')

    def test_invalid_time(self):
        for trip in [('24:00', '09:00'), ('08:00', '12:60'),
                     ('8:00', '09:00'), ('08:00', None)]:
            with self.subTest(trip=trip):
                with self.assertRaises(ValueError):
                    daily([('06:00', '07:00'), trip])


if __name__ == '__main__':
    unittest.main()
