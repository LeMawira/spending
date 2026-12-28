import unittest
from datetime import date

from periods import daily_totals, in_period, parse_amount, parse_date, period_range, sky_at, step_period, total


class PeriodTests(unittest.TestCase):
    def check_range(self, kind, day, start, end):
        self.assertEqual(period_range(kind, parse_date(day)), (parse_date(start), parse_date(end)))

    def test_periods_start_and_end_on_the_right_days(self):
        self.check_range("day", "2026-12-15", "2026-12-15", "2026-12-15")
        # 13 Dec 2026 is a Sunday, 14 Dec a Monday
        self.check_range("week", "2026-12-13", "2026-12-07", "2026-12-13")
        self.check_range("week", "2026-12-14", "2026-12-14", "2026-12-20")
        # across a month and a year
        self.check_range("week", "2027-01-01", "2026-12-28", "2027-01-03")
        self.check_range("month", "2028-02-10", "2028-02-01", "2028-02-29")
        self.check_range("month", "2026-01-31", "2026-01-01", "2026-01-31")

    def test_stepping_moves_exactly_one_period(self):
        self.assertEqual(step_period("month", date(2026, 3, 31), -1), date(2026, 2, 1))
        self.assertEqual(step_period("month", date(2026, 12, 31), 1), date(2027, 1, 1))
        self.assertEqual(step_period("week", date(2027, 1, 1), -1), date(2026, 12, 21))
        self.assertEqual(step_period("day", date(2027, 1, 1), -1), date(2026, 12, 31))

    def test_totals_are_exact_and_only_count_their_own_period(self):
        expenses = [
            {"amount": 10, "date": "2026-11-30"},
            {"amount": 20, "date": "2026-12-01"},
            {"amount": 1250, "date": "2026-12-15"},
        ]
        self.assertEqual(total(in_period(expenses, "day", date(2026, 12, 15))), 1250)
        self.assertEqual(total(in_period(expenses, "week", date(2026, 12, 1))), 30)
        self.assertEqual(total(in_period(expenses, "month", date(2026, 12, 15))), 1270)
        self.assertEqual(total([]), 0)

    def test_amounts_parse_to_hundredths_and_bad_ones_are_rejected(self):
        self.assertEqual(parse_amount("12.50"), 1250)
        self.assertEqual(parse_amount(" 12,5 "), 1250)
        self.assertEqual(parse_amount(".05"), 5)
        self.assertEqual(parse_amount("1.10"), 110)
        for bad in ["", "0", "0.00", "-5", "1.234", "1,250", "abc", "1e3", "."]:
            self.assertIsNone(parse_amount(bad), bad)

    def test_only_real_dates_in_one_style_are_accepted(self):
        self.assertEqual(parse_date("2026-12-15"), date(2026, 12, 15))
        for bad in ["", "20261215", "2026-02-30", "15/12/2026"]:
            with self.assertRaises(ValueError):
                parse_date(bad)

    def test_daily_totals_cover_every_day_and_add_up_to_the_period_total(self):
        expenses = [
            {"amount": 100, "date": "2028-01-31"},
            {"amount": 250, "date": "2028-02-01"},
            {"amount": 5, "date": "2028-02-29"},
            {"amount": 10, "date": "2028-02-29"},
        ]
        days = daily_totals(expenses, "month", date(2028, 2, 10))
        self.assertEqual(len(days), 29)
        self.assertEqual(days[0], {"date": date(2028, 2, 1), "amount": 250})
        self.assertEqual(days[1], {"date": date(2028, 2, 2), "amount": 0})
        self.assertEqual(days[28], {"date": date(2028, 2, 29), "amount": 15})
        self.assertEqual(total(days), total(in_period(expenses, "month", date(2028, 2, 10))))

    def test_the_sun_crosses_by_day_and_the_moon_by_night(self):
        self.assertEqual(sky_at(6), {"body": "sun", "across": 0, "height": 0, "warm": 1, "night": 0})
        self.assertEqual(sky_at(12), {"body": "sun", "across": 0.5, "height": 1, "warm": 0, "night": 0})
        self.assertEqual(sky_at(18), {"body": "moon", "across": 0, "height": 0, "warm": 1, "night": 0})
        self.assertEqual(sky_at(0), {"body": "moon", "across": 0.5, "height": 1, "warm": 0, "night": 1})
        self.assertEqual(sky_at(3)["across"], 0.75)
        for hour, body in [(5 + 59 / 60, "moon"), (17 + 59 / 60, "sun")]:
            sky = sky_at(hour)
            self.assertEqual(sky["body"], body)
            self.assertTrue(sky["across"] > 0.99 and sky["night"] < 0.01 and sky["warm"] > 0.99)


if __name__ == "__main__":
    unittest.main()
