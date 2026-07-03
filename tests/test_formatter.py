import unittest

from worldcup_ref_bot.formatter import MAX_POST_LEN, format_thread
from worldcup_ref_bot.pipeline import build_crew_report, build_prediction
from worldcup_ref_bot.providers.sample import SampleProvider


class FormatterTests(unittest.TestCase):
    """End-to-end over the sample dataset: provider -> pipeline -> posts."""

    @classmethod
    def setUpClass(cls):
        cls.provider = SampleProvider()
        cls.fixtures = cls.provider.remaining_fixtures()

    def thread_for(self, fixture):
        report = build_crew_report(self.provider, fixture)
        self.assertIsNotNone(report)
        prediction = build_prediction(self.provider, fixture)
        return format_thread(report, prediction), prediction

    def test_posts_fit_x_limit(self):
        for fixture in self.fixtures:
            posts, _ = self.thread_for(fixture)
            for post in posts:
                self.assertLessEqual(len(post), MAX_POST_LEN, post)

    def test_rating_version_tag_present_in_every_ref_post(self):
        for fixture in self.fixtures:
            posts, _ = self.thread_for(fixture)
            self.assertIn("WRB-v1", posts[0])

    def test_forecast_only_when_lineups_available(self):
        with_lineups, prediction = self.thread_for(self.fixtures[0])
        self.assertIsNotNone(prediction)
        self.assertEqual(len(with_lineups), 3)
        self.assertIn("FORECAST", with_lineups[2])

        without, prediction = self.thread_for(self.fixtures[1])
        self.assertIsNone(prediction)
        self.assertEqual(len(without), 2)

    def test_crew_post_lists_both_line_judges(self):
        posts, _ = self.thread_for(self.fixtures[0])
        crew = posts[1]
        self.assertIn("J. Bravo", crew)
        self.assertIn("L. Ortiz", crew)
        self.assertIn("VAR:", crew)


if __name__ == "__main__":
    unittest.main()
