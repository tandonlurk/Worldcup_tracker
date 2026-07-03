import unittest

from worldcup_ref_bot.models import ARMatchRecord, RefMatchRecord
from worldcup_ref_bot.ratings import RATING_VERSION, rate_assistant, rate_referee


def ref_record(match_id="m1", date="2026-06-01", **kw):
    defaults = dict(
        competition="World Cup", fouls=24, yellows=4, reds=0,
        penalties=0, var_reviews=1, var_overturns=0,
    )
    defaults.update(kw)
    return RefMatchRecord(match_id=match_id, date=date, **defaults)


def ar_record(match_id="m1", date="2026-06-01", **kw):
    defaults = dict(flags=4, correct_flags=4, tight_calls=1, tight_correct=1)
    defaults.update(kw)
    return ARMatchRecord(match_id=match_id, date=date, **defaults)


class RefereeRatingTests(unittest.TestCase):
    def test_deterministic_and_versioned(self):
        records = [ref_record(match_id=f"m{i}", date=f"2026-06-{i:02d}") for i in range(1, 9)]
        a, b = rate_referee(records), rate_referee(records)
        self.assertEqual(a, b)
        self.assertEqual(a.version, RATING_VERSION)

    def test_bounds(self):
        clean = [ref_record(match_id=f"m{i}", date=f"2026-06-{i:02d}") for i in range(1, 9)]
        chaos = [
            ref_record(match_id=f"m{i}", date=f"2026-06-{i:02d}",
                       fouls=40, yellows=i, reds=2, penalties=3,
                       var_reviews=4, var_overturns=3)
            for i in range(1, 9)
        ]
        for rating in (rate_referee(clean), rate_referee(chaos)):
            self.assertGreaterEqual(rating.score, 0)
            self.assertLessEqual(rating.score, 100)
        self.assertGreater(rate_referee(clean).score, rate_referee(chaos).score)

    def test_overturns_lower_rating(self):
        base = [ref_record(match_id=f"m{i}", date=f"2026-06-{i:02d}") for i in range(1, 9)]
        sloppy = [
            ref_record(match_id=f"m{i}", date=f"2026-06-{i:02d}", var_overturns=1)
            for i in range(1, 9)
        ]
        self.assertGreater(rate_referee(base).score, rate_referee(sloppy).score)

    def test_inconsistent_cards_lower_rating(self):
        steady = [
            ref_record(match_id=f"m{i}", date=f"2026-06-{i:02d}", yellows=4)
            for i in range(1, 9)
        ]
        erratic = [
            ref_record(match_id=f"m{i}", date=f"2026-06-{i:02d}", yellows=(1 if i % 2 else 8))
            for i in range(1, 9)
        ]
        self.assertGreater(rate_referee(steady).score, rate_referee(erratic).score)

    def test_empty_history(self):
        rating = rate_referee([])
        self.assertEqual(rating.score, 0)
        self.assertEqual(rating.matches_sampled, 0)

    def test_weights_sum_to_one(self):
        rating = rate_referee([ref_record()])
        self.assertAlmostEqual(sum(s.weight for s in rating.subscores), 1.0)


class AssistantRatingTests(unittest.TestCase):
    def test_perfect_beats_erratic(self):
        perfect = [ar_record(match_id=f"m{i}", date=f"2026-06-{i:02d}") for i in range(1, 7)]
        erratic = [
            ar_record(match_id=f"m{i}", date=f"2026-06-{i:02d}",
                      flags=9, correct_flags=5, tight_calls=4, tight_correct=1)
            for i in range(1, 7)
        ]
        self.assertGreater(rate_assistant(perfect).score, rate_assistant(erratic).score)

    def test_bounds_and_version(self):
        rating = rate_assistant([ar_record()])
        self.assertGreaterEqual(rating.score, 0)
        self.assertLessEqual(rating.score, 100)
        self.assertEqual(rating.version, RATING_VERSION)

    def test_no_flags_is_neutral_not_crash(self):
        rating = rate_assistant([
            ar_record(flags=0, correct_flags=0, tight_calls=0, tight_correct=0)
        ])
        self.assertGreater(rating.score, 0)


if __name__ == "__main__":
    unittest.main()
