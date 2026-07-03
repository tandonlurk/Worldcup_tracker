import unittest

from worldcup_ref_bot.models import Fixture, LineupPlayer, TeamLineup
from worldcup_ref_bot.predictor import predict


def player(pos="MF", fouls=1.0, fouled=1.0, offsides=0.1, cards=0.1, name="P"):
    return LineupPlayer(
        name=name, position=pos, fouls_per90=fouls,
        fouled_per90=fouled, offsides_per90=offsides, cards_per90=cards,
    )


def lineup(team="A", fouls=1.0, offsides=0.2, line_height=0.5, pressing=0.5):
    players = tuple(
        player(name=f"{team}{i}", fouls=fouls, offsides=offsides) for i in range(11)
    )
    return TeamLineup(
        team=team, formation="4-4-2", players=players,
        line_height=line_height, pressing_intensity=pressing,
    )


FIXTURE = Fixture(
    match_id="t1", kickoff_utc="2026-07-04T20:00:00+00:00", stage="Round of 16",
    home="A", away="B", venue="V", knockout=True,
)

NEUTRAL_REF = {"fpm": 24.0, "ypm": 3.8, "rpm": 0.15, "ppm": 0.3, "reviews_pm": 0.9}


class PredictorTests(unittest.TestCase):
    def test_aggressive_lineups_mean_more_fouls(self):
        calm = predict(FIXTURE, lineup(fouls=0.7), lineup("B", fouls=0.7), NEUTRAL_REF)
        spicy = predict(FIXTURE, lineup(fouls=1.8), lineup("B", fouls=1.8), NEUTRAL_REF)
        self.assertGreater(spicy.fouls, calm.fouls)

    def test_whistle_happy_ref_raises_calls(self):
        lenient = dict(NEUTRAL_REF, fpm=19.0)
        strict = dict(NEUTRAL_REF, fpm=31.0)
        low = predict(FIXTURE, lineup(), lineup("B"), lenient)
        high = predict(FIXTURE, lineup(), lineup("B"), strict)
        self.assertGreater(high.fouls, low.fouls)

    def test_high_line_opponent_means_more_offsides(self):
        deep = predict(
            FIXTURE, lineup(offsides=0.6), lineup("B", line_height=0.2), NEUTRAL_REF
        )
        high = predict(
            FIXTURE, lineup(offsides=0.6), lineup("B", line_height=0.9), NEUTRAL_REF
        )
        self.assertGreater(high.offsides, deep.offsides)

    def test_review_prone_ref_raises_var_index(self):
        quiet = predict(FIXTURE, lineup(), lineup("B"), dict(NEUTRAL_REF, reviews_pm=0.3))
        busy = predict(FIXTURE, lineup(), lineup("B"), dict(NEUTRAL_REF, reviews_pm=2.2))
        self.assertGreater(busy.var_index, quiet.var_index)

    def test_var_index_bounded(self):
        extreme = predict(
            FIXTURE,
            lineup(fouls=3.0, offsides=1.5),
            lineup("B", fouls=3.0, offsides=1.5, line_height=1.0),
            dict(NEUTRAL_REF, reviews_pm=5.0),
        )
        self.assertLessEqual(extreme.var_index, 10.0)
        self.assertGreaterEqual(extreme.var_index, 0.0)

    def test_buckets_and_drivers_present(self):
        p = predict(FIXTURE, lineup(), lineup("B"), NEUTRAL_REF)
        for bucket in (p.fouls_bucket, p.cards_bucket, p.offsides_bucket, p.var_bucket):
            self.assertTrue(bucket)
        self.assertLessEqual(len(p.drivers), 3)

    def test_missing_ref_tendencies_still_predicts(self):
        p = predict(FIXTURE, lineup(), lineup("B"), {})
        self.assertGreater(p.fouls, 0)


if __name__ == "__main__":
    unittest.main()
