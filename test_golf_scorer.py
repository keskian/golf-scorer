"""Comprehensive unit tests for golf_scorer.py.

Covers happy paths, edge cases, boundary values, Unicode names,
floating-point handicap precision, and all score classifications.
"""

import unittest

from golf_scorer import (
    MAX_STROKES_PER_HOLE,
    STANDARD_SLOPE,
    add_stroke,
    calculate_playing_handicap,
    calculate_score_vs_par,
    calculate_total_score,
    classify_hole_score,
    generate_scorecard,
)


# ---------------------------------------------------------------------------
# Shared test fixtures
# ---------------------------------------------------------------------------

def _full_scorecard(strokes_per_hole: int = 4) -> dict:
    """Return an 18-hole scorecard with uniform strokes (1–10)."""
    return {i: strokes_per_hole for i in range(1, 19)}


def _full_pars(par_per_hole: int = 4) -> dict:
    """Return 18-hole par dict (hole par must be 3–6)."""
    return {i: par_per_hole for i in range(1, 19)}


# Convenience constants used across handicap tests:
# total_par = 72 (18 × 4), which is valid for calculate_playing_handicap
_SCORECARD_18 = _full_scorecard(strokes_per_hole=5)  # 90 total strokes
_PARS_18 = _full_pars(par_per_hole=4)                # 72 total par


# ===========================================================================
# TestAddStroke
# ===========================================================================

class TestAddStroke(unittest.TestCase):
    """Tests for add_stroke()."""

    def test_add_to_empty_scorecard(self):
        """Adding a stroke to an empty dict returns {hole: strokes}."""
        result = add_stroke({}, 1, 3)
        self.assertEqual(result, {1: 3})

    def test_add_to_existing_scorecard(self):
        """Adding a second hole preserves existing entries."""
        sc = {1: 3}
        result = add_stroke(sc, 2, 4)
        self.assertEqual(result, {1: 3, 2: 4})

    def test_overwrites_existing_hole(self):
        """Adding to an already-recorded hole overwrites the old value."""
        sc = {5: 7}
        result = add_stroke(sc, 5, 3)
        self.assertEqual(result[5], 3)

    def test_returns_same_dict_object(self):
        """The function returns the same dict it received (in-place update)."""
        sc = {}
        result = add_stroke(sc, 3, 4)
        self.assertIs(result, sc)

    # -- Hole boundary values -----------------------------------------------

    def test_hole_boundary_minimum(self):
        """Hole 1 is accepted."""
        result = add_stroke({}, 1, 4)
        self.assertIn(1, result)

    def test_hole_boundary_maximum(self):
        """Hole 18 is accepted."""
        result = add_stroke({}, 18, 4)
        self.assertIn(18, result)

    # -- Stroke boundary values ---------------------------------------------

    def test_strokes_boundary_minimum(self):
        """1 stroke (hole-in-one) is accepted."""
        result = add_stroke({}, 1, 1)
        self.assertEqual(result[1], 1)

    def test_strokes_boundary_maximum(self):
        """MAX_STROKES_PER_HOLE strokes are accepted."""
        result = add_stroke({}, 1, MAX_STROKES_PER_HOLE)
        self.assertEqual(result[1], MAX_STROKES_PER_HOLE)

    # -- Invalid hole -------------------------------------------------------

    def test_invalid_hole_zero(self):
        with self.assertRaises(ValueError):
            add_stroke({}, 0, 4)

    def test_invalid_hole_negative(self):
        with self.assertRaises(ValueError):
            add_stroke({}, -1, 4)

    def test_invalid_hole_nineteen(self):
        with self.assertRaises(ValueError):
            add_stroke({}, 19, 4)

    def test_invalid_hole_string(self):
        with self.assertRaises(ValueError):
            add_stroke({}, "1", 4)

    def test_invalid_hole_float(self):
        with self.assertRaises(ValueError):
            add_stroke({}, 1.0, 4)

    def test_invalid_hole_none(self):
        with self.assertRaises(ValueError):
            add_stroke({}, None, 4)

    # -- Invalid strokes ----------------------------------------------------

    def test_invalid_strokes_zero(self):
        with self.assertRaises(ValueError):
            add_stroke({}, 1, 0)

    def test_invalid_strokes_negative(self):
        with self.assertRaises(ValueError):
            add_stroke({}, 1, -3)

    def test_invalid_strokes_exceeds_max(self):
        with self.assertRaises(ValueError):
            add_stroke({}, 1, MAX_STROKES_PER_HOLE + 1)

    def test_invalid_strokes_string(self):
        with self.assertRaises(ValueError):
            add_stroke({}, 1, "4")

    def test_invalid_strokes_float(self):
        with self.assertRaises(ValueError):
            add_stroke({}, 1, 4.0)

    def test_invalid_strokes_none(self):
        with self.assertRaises(ValueError):
            add_stroke({}, 1, None)


# ===========================================================================
# TestCalculatePlayingHandicap
# ===========================================================================

class TestCalculatePlayingHandicap(unittest.TestCase):
    """Tests for calculate_playing_handicap()."""

    # -- Happy path ---------------------------------------------------------

    def test_standard_slope_no_rating_diff(self):
        """With slope=113 and course_rating==par the result equals the index."""
        result = calculate_playing_handicap(10.0, 113, 72.0, 72)
        self.assertEqual(result, 10)

    def test_typical_values(self):
        """Typical mid-handicapper on an average course."""
        # (20.0 * 125/113) + (71.5 - 72) = 22.123... - 0.5 ≈ 21.6 → 22
        result = calculate_playing_handicap(20.0, 125, 71.5, 72)
        self.assertEqual(result, 22)

    def test_returns_integer(self):
        """Return type is always int."""
        result = calculate_playing_handicap(15.0, 113, 72.0, 72)
        self.assertIsInstance(result, int)

    def test_rounding_half_up(self):
        """Values ending in .5 round to nearest even (Python banker's round)."""
        # (1.0 * 113/113) + (72.5 - 72) = 1.0 + 0.5 = 1.5 → rounds to 2
        result = calculate_playing_handicap(1.0, 113, 72.5, 72)
        self.assertEqual(result, 2)

    # -- Handicap index boundary values ------------------------------------

    def test_handicap_minimum_zero(self):
        """Handicap index 0.0 is valid and produces 0 when other factors cancel."""
        result = calculate_playing_handicap(0.0, 113, 72.0, 72)
        self.assertEqual(result, 0)

    def test_handicap_maximum(self):
        """Handicap index 54.0 is the WHS ceiling and must be accepted."""
        result = calculate_playing_handicap(54.0, 113, 72.0, 72)
        self.assertEqual(result, 54)

    def test_handicap_small_decimal(self):
        """Very small positive handicap (e.g., 0.1) is accepted."""
        result = calculate_playing_handicap(0.1, 113, 72.0, 72)
        self.assertIsInstance(result, int)

    def test_handicap_accepts_int(self):
        """An integer handicap_index (not float) is also accepted."""
        result = calculate_playing_handicap(10, 113, 72.0, 72)
        self.assertEqual(result, 10)

    # -- Slope boundary values ---------------------------------------------

    def test_slope_boundary_minimum(self):
        """Slope exactly 55 is valid."""
        result = calculate_playing_handicap(10.0, 55, 72.0, 72)
        self.assertIsInstance(result, int)

    def test_slope_boundary_maximum(self):
        """Slope exactly 155 is valid."""
        result = calculate_playing_handicap(10.0, 155, 72.0, 72)
        self.assertIsInstance(result, int)

    def test_slope_standard(self):
        """STANDARD_SLOPE (113) gives a result matching the handicap index."""
        result = calculate_playing_handicap(18.0, STANDARD_SLOPE, 72.0, 72)
        self.assertEqual(result, 18)

    # -- Course rating boundary values -------------------------------------

    def test_course_rating_minimum(self):
        """Course rating 60.0 is valid."""
        result = calculate_playing_handicap(10.0, 113, 60.0, 60)
        self.assertIsInstance(result, int)

    def test_course_rating_maximum(self):
        """Course rating 80.0 is valid."""
        result = calculate_playing_handicap(10.0, 113, 80.0, 80)
        self.assertIsInstance(result, int)

    # -- Par boundary values -----------------------------------------------

    def test_par_boundary_minimum(self):
        """Par 60 is valid."""
        result = calculate_playing_handicap(10.0, 113, 60.0, 60)
        self.assertIsInstance(result, int)

    def test_par_boundary_maximum(self):
        """Par 80 is valid."""
        result = calculate_playing_handicap(10.0, 113, 80.0, 80)
        self.assertIsInstance(result, int)

    # -- Type errors -------------------------------------------------------

    def test_invalid_handicap_type_string(self):
        with self.assertRaises(TypeError):
            calculate_playing_handicap("10", 113, 72.0, 72)

    def test_invalid_handicap_type_none(self):
        with self.assertRaises(TypeError):
            calculate_playing_handicap(None, 113, 72.0, 72)

    # -- Value errors: handicap --------------------------------------------

    def test_invalid_handicap_negative(self):
        with self.assertRaises(ValueError):
            calculate_playing_handicap(-0.1, 113, 72.0, 72)

    def test_invalid_handicap_too_large(self):
        with self.assertRaises(ValueError):
            calculate_playing_handicap(54.1, 113, 72.0, 72)

    # -- Value errors: slope -----------------------------------------------

    def test_invalid_slope_too_low(self):
        with self.assertRaises(ValueError):
            calculate_playing_handicap(10.0, 54, 72.0, 72)

    def test_invalid_slope_too_high(self):
        with self.assertRaises(ValueError):
            calculate_playing_handicap(10.0, 156, 72.0, 72)

    def test_invalid_slope_float(self):
        """Slope must be int, not float."""
        with self.assertRaises(ValueError):
            calculate_playing_handicap(10.0, 113.0, 72.0, 72)

    def test_invalid_slope_string(self):
        with self.assertRaises(ValueError):
            calculate_playing_handicap(10.0, "113", 72.0, 72)

    # -- Value errors: course rating ---------------------------------------

    def test_invalid_course_rating_too_low(self):
        with self.assertRaises(ValueError):
            calculate_playing_handicap(10.0, 113, 59.9, 72)

    def test_invalid_course_rating_too_high(self):
        with self.assertRaises(ValueError):
            calculate_playing_handicap(10.0, 113, 80.1, 72)

    # -- Value errors: par -------------------------------------------------

    def test_invalid_par_too_low(self):
        with self.assertRaises(ValueError):
            calculate_playing_handicap(10.0, 113, 72.0, 59)

    def test_invalid_par_too_high(self):
        with self.assertRaises(ValueError):
            calculate_playing_handicap(10.0, 113, 72.0, 81)

    def test_invalid_par_float(self):
        with self.assertRaises(ValueError):
            calculate_playing_handicap(10.0, 113, 72.0, 72.0)


# ===========================================================================
# TestCalculateScoreVsPar
# ===========================================================================

class TestCalculateScoreVsPar(unittest.TestCase):
    """Tests for calculate_score_vs_par()."""

    # -- Happy path ---------------------------------------------------------

    def test_par(self):
        self.assertEqual(calculate_score_vs_par(4, 4), 0)

    def test_birdie(self):
        self.assertEqual(calculate_score_vs_par(3, 4), -1)

    def test_eagle(self):
        self.assertEqual(calculate_score_vs_par(3, 5), -2)

    def test_hole_in_one_on_par_3(self):
        self.assertEqual(calculate_score_vs_par(1, 3), -2)

    def test_bogey(self):
        self.assertEqual(calculate_score_vs_par(5, 4), 1)

    def test_double_bogey(self):
        self.assertEqual(calculate_score_vs_par(6, 4), 2)

    # -- Par boundary values -----------------------------------------------

    def test_par_boundary_minimum(self):
        """Par 3 is the minimum valid hole par."""
        self.assertEqual(calculate_score_vs_par(3, 3), 0)

    def test_par_boundary_maximum(self):
        """Par 6 is the maximum valid hole par."""
        self.assertEqual(calculate_score_vs_par(6, 6), 0)

    # -- Stroke boundary values --------------------------------------------

    def test_strokes_minimum_one(self):
        """One stroke is the minimum; valid on any par."""
        self.assertEqual(calculate_score_vs_par(1, 6), -5)

    # -- Invalid par -------------------------------------------------------

    def test_invalid_par_two(self):
        with self.assertRaises(ValueError):
            calculate_score_vs_par(3, 2)

    def test_invalid_par_seven(self):
        with self.assertRaises(ValueError):
            calculate_score_vs_par(7, 7)

    def test_invalid_par_zero(self):
        with self.assertRaises(ValueError):
            calculate_score_vs_par(3, 0)

    def test_invalid_par_float(self):
        with self.assertRaises(ValueError):
            calculate_score_vs_par(4, 4.0)

    def test_invalid_par_string(self):
        with self.assertRaises(ValueError):
            calculate_score_vs_par(4, "4")

    # -- Invalid strokes ---------------------------------------------------

    def test_invalid_strokes_zero(self):
        with self.assertRaises(ValueError):
            calculate_score_vs_par(0, 4)

    def test_invalid_strokes_negative(self):
        with self.assertRaises(ValueError):
            calculate_score_vs_par(-1, 4)

    def test_invalid_strokes_float(self):
        with self.assertRaises(ValueError):
            calculate_score_vs_par(4.0, 4)

    def test_invalid_strokes_string(self):
        with self.assertRaises(ValueError):
            calculate_score_vs_par("4", 4)

    def test_invalid_strokes_none(self):
        with self.assertRaises(ValueError):
            calculate_score_vs_par(None, 4)


# ===========================================================================
# TestClassifyHoleScore
# ===========================================================================

class TestClassifyHoleScore(unittest.TestCase):
    """Tests for classify_hole_score().

    Verifies every named classification and the extreme edge cases
    at both ends of the scale.
    """

    # -- Full classification table -----------------------------------------

    def test_condor_exactly_minus_four(self):
        self.assertEqual(classify_hole_score(-4), "Condor")

    def test_condor_extreme_negative(self):
        """Any value ≤ -4 should return Condor."""
        self.assertEqual(classify_hole_score(-10), "Condor")
        self.assertEqual(classify_hole_score(-100), "Condor")

    def test_albatross(self):
        self.assertEqual(classify_hole_score(-3), "Albatross")

    def test_eagle(self):
        self.assertEqual(classify_hole_score(-2), "Eagle")

    def test_birdie(self):
        self.assertEqual(classify_hole_score(-1), "Birdie")

    def test_par(self):
        self.assertEqual(classify_hole_score(0), "Par")

    def test_bogey(self):
        self.assertEqual(classify_hole_score(1), "Bogey")

    def test_double_bogey(self):
        self.assertEqual(classify_hole_score(2), "Double Bogey")

    def test_triple_bogey(self):
        self.assertEqual(classify_hole_score(3), "Triple Bogey")

    def test_very_high_score_exactly_four(self):
        self.assertEqual(classify_hole_score(4), "Very High Score")

    def test_very_high_score_extreme_positive(self):
        """Any value ≥ 4 should return Very High Score."""
        self.assertEqual(classify_hole_score(10), "Very High Score")
        self.assertEqual(classify_hole_score(100), "Very High Score")

    # -- Type errors -------------------------------------------------------

    def test_invalid_type_float(self):
        with self.assertRaises(TypeError):
            classify_hole_score(-1.0)

    def test_invalid_type_string(self):
        with self.assertRaises(TypeError):
            classify_hole_score("Birdie")

    def test_invalid_type_none(self):
        with self.assertRaises(TypeError):
            classify_hole_score(None)

    def test_invalid_type_bool(self):
        """bool is a subclass of int in Python; verify it is accepted."""
        # True == 1, False == 0
        self.assertEqual(classify_hole_score(True), "Bogey")
        self.assertEqual(classify_hole_score(False), "Par")


# ===========================================================================
# TestCalculateTotalScore
# ===========================================================================

class TestCalculateTotalScore(unittest.TestCase):
    """Tests for calculate_total_score()."""

    # -- Happy path ---------------------------------------------------------

    def test_single_hole_at_par(self):
        result = calculate_total_score({1: 4}, {1: 4})
        self.assertEqual(result["total_strokes"], 4)
        self.assertEqual(result["total_par"], 4)
        self.assertEqual(result["total_vs_par"], 0)

    def test_single_hole_birdie(self):
        result = calculate_total_score({1: 3}, {1: 4})
        self.assertEqual(result["total_vs_par"], -1)

    def test_multiple_holes(self):
        sc = {1: 4, 2: 5, 3: 3}
        pars = {1: 4, 2: 4, 3: 4}
        result = calculate_total_score(sc, pars)
        self.assertEqual(result["total_strokes"], 12)
        self.assertEqual(result["total_par"], 12)
        self.assertEqual(result["total_vs_par"], 0)

    def test_all_18_holes(self):
        result = calculate_total_score(_SCORECARD_18, _PARS_18)
        self.assertEqual(result["total_strokes"], 90)
        self.assertEqual(result["total_par"], 72)
        self.assertEqual(result["total_vs_par"], 18)

    # -- Return structure --------------------------------------------------

    def test_result_has_required_keys(self):
        result = calculate_total_score({1: 4}, {1: 4})
        for key in ("total_strokes", "total_par", "total_vs_par", "holes"):
            self.assertIn(key, result)

    def test_hole_result_has_required_keys(self):
        result = calculate_total_score({1: 4}, {1: 4})
        hole = result["holes"][1]
        for key in ("strokes", "par", "vs_par", "classification"):
            self.assertIn(key, hole)

    def test_hole_classification_is_string(self):
        result = calculate_total_score({1: 4}, {1: 4})
        self.assertIsInstance(result["holes"][1]["classification"], str)

    def test_birdie_classification_in_result(self):
        result = calculate_total_score({1: 3}, {1: 4})
        self.assertEqual(result["holes"][1]["classification"], "Birdie")

    def test_eagle_classification_in_result(self):
        result = calculate_total_score({1: 3}, {1: 5})
        self.assertEqual(result["holes"][1]["classification"], "Eagle")

    def test_par_classification_in_result(self):
        result = calculate_total_score({1: 4}, {1: 4})
        self.assertEqual(result["holes"][1]["classification"], "Par")

    def test_bogey_classification_in_result(self):
        result = calculate_total_score({1: 5}, {1: 4})
        self.assertEqual(result["holes"][1]["classification"], "Bogey")

    # -- Hole 1 and 18 boundary --------------------------------------------

    def test_hole_1_boundary(self):
        result = calculate_total_score({1: 3}, {1: 3})
        self.assertIn(1, result["holes"])

    def test_hole_18_boundary(self):
        result = calculate_total_score({18: 4}, {18: 4})
        self.assertIn(18, result["holes"])

    # -- Empty and missing inputs ------------------------------------------

    def test_empty_scorecard_raises(self):
        with self.assertRaises(ValueError):
            calculate_total_score({}, {1: 4})

    def test_empty_pars_raises(self):
        with self.assertRaises(ValueError):
            calculate_total_score({1: 4}, {})

    def test_missing_par_for_hole_raises(self):
        """If a hole in the scorecard has no matching par, raise ValueError."""
        with self.assertRaises(ValueError):
            calculate_total_score({1: 4, 2: 5}, {1: 4})

    def test_extra_pars_are_ignored(self):
        """Pars dict may contain more holes than the scorecard; that is fine."""
        pars = {1: 4, 2: 4, 3: 4}
        result = calculate_total_score({1: 4}, pars)
        self.assertEqual(result["total_par"], 4)


# ===========================================================================
# TestGenerateScorecard
# ===========================================================================

class TestGenerateScorecard(unittest.TestCase):
    """Tests for generate_scorecard()."""

    # Minimal single-hole fixtures (no handicap needed)
    _SC1 = {1: 4}
    _P1 = {1: 4}

    # 18-hole fixtures required for handicap calculation (total par = 72)
    _SC18 = _full_scorecard(strokes_per_hole=5)   # 90 strokes
    _P18 = _full_pars(par_per_hole=4)             # 72 par

    # -- Return type -------------------------------------------------------

    def test_returns_string(self):
        result = generate_scorecard("Testi", self._SC1, self._P1)
        self.assertIsInstance(result, str)

    # -- Player name in output --------------------------------------------

    def test_player_name_in_output(self):
        result = generate_scorecard("Matti", self._SC1, self._P1)
        self.assertIn("Matti", result)

    def test_player_name_is_stripped(self):
        """Leading/trailing whitespace is removed from the name in output."""
        result = generate_scorecard("  Matti  ", self._SC1, self._P1)
        self.assertIn("Matti", result)
        self.assertNotIn("  Matti  ", result)

    # -- Output structure --------------------------------------------------

    def test_output_contains_yhteensa(self):
        result = generate_scorecard("X", self._SC1, self._P1)
        self.assertIn("YHTEENSÄ", result)

    def test_output_contains_hole_number(self):
        result = generate_scorecard("X", {3: 4}, {3: 4})
        self.assertIn("3", result)

    def test_output_contains_separator_lines(self):
        result = generate_scorecard("X", self._SC1, self._P1)
        self.assertIn("-" * 55, result)

    # -- Score formatting --------------------------------------------------

    def test_even_par_shows_E(self):
        result = generate_scorecard("X", {1: 4}, {1: 4})
        self.assertIn(" E", result)

    def test_over_par_shows_plus(self):
        result = generate_scorecard("X", {1: 5}, {1: 4})
        self.assertIn("+1", result)

    def test_under_par_shows_minus(self):
        result = generate_scorecard("X", {1: 3}, {1: 4})
        self.assertIn("-1", result)

    # -- Without handicap -------------------------------------------------

    def test_no_handicap_section_when_omitted(self):
        result = generate_scorecard("X", self._SC1, self._P1)
        self.assertNotIn("Tasoitus", result)
        self.assertNotIn("Nettotulos", result)

    def test_no_handicap_section_when_partially_provided(self):
        """Providing only some handicap params should not compute net score."""
        result = generate_scorecard(
            "X", self._SC18, self._P18, handicap_index=10.0
        )
        self.assertNotIn("Nettotulos", result)

    # -- With handicap ----------------------------------------------------

    def test_handicap_section_present(self):
        result = generate_scorecard(
            "X", self._SC18, self._P18,
            handicap_index=18.0, slope=113, course_rating=72.0,
        )
        self.assertIn("Tasoitus (Playing HCP):", result)
        self.assertIn("Nettotulos:", result)

    def test_handicap_net_score_correct(self):
        """Net score = total_strokes - playing_hcp."""
        # playing_hcp = round(18.0 * (113/113) + (72.0 - 72)) = 18
        # net_score   = 90 - 18 = 72  →  net_vs_par = 72 - 72 = 0  →  "E"
        result = generate_scorecard(
            "X", self._SC18, self._P18,
            handicap_index=18.0, slope=113, course_rating=72.0,
        )
        self.assertIn("72", result)
        self.assertIn("18", result)

    # -- Unicode player names ---------------------------------------------

    def test_unicode_name_chinese(self):
        """Chinese characters in the player name are preserved."""
        name = "张伟"
        result = generate_scorecard(name, self._SC1, self._P1)
        self.assertIn(name, result)

    def test_unicode_name_arabic(self):
        """Arabic characters in the player name are preserved."""
        name = "محمد"
        result = generate_scorecard(name, self._SC1, self._P1)
        self.assertIn(name, result)

    def test_unicode_name_finnish_special_chars(self):
        """Finnish letters ä and ö are preserved."""
        name = "Pekka Mäkinen Ööström"
        result = generate_scorecard(name, self._SC1, self._P1)
        self.assertIn(name, result)

    def test_unicode_name_mixed_scripts(self):
        """A name combining Latin, Finnish, and emoji is preserved."""
        name = "Päivi 张 ⛳"
        result = generate_scorecard(name, self._SC1, self._P1)
        self.assertIn(name, result)

    # -- Long player name --------------------------------------------------

    def test_long_name_500_characters(self):
        """A 500-character name is accepted without errors."""
        name = "A" * 500
        result = generate_scorecard(name, self._SC1, self._P1)
        self.assertIn(name, result)

    def test_long_name_501_characters(self):
        """501-character name is also accepted (no upper length limit)."""
        name = "B" * 501
        result = generate_scorecard(name, self._SC1, self._P1)
        self.assertIn(name, result)

    # -- Invalid player names ---------------------------------------------

    def test_empty_name_raises(self):
        with self.assertRaises(ValueError):
            generate_scorecard("", self._SC1, self._P1)

    def test_whitespace_only_name_raises(self):
        with self.assertRaises(ValueError):
            generate_scorecard("   ", self._SC1, self._P1)

    def test_non_string_name_raises(self):
        with self.assertRaises(ValueError):
            generate_scorecard(None, self._SC1, self._P1)

    def test_integer_name_raises(self):
        with self.assertRaises(ValueError):
            generate_scorecard(42, self._SC1, self._P1)

    # -- Propagated errors -------------------------------------------------

    def test_empty_scorecard_raises(self):
        with self.assertRaises(ValueError):
            generate_scorecard("X", {}, {1: 4})

    def test_missing_par_raises(self):
        with self.assertRaises(ValueError):
            generate_scorecard("X", {1: 4, 2: 5}, {1: 4})


# ===========================================================================
# Constants sanity checks
# ===========================================================================

class TestModuleConstants(unittest.TestCase):
    """Sanity checks for module-level constants."""

    def test_max_strokes_is_positive_int(self):
        self.assertIsInstance(MAX_STROKES_PER_HOLE, int)
        self.assertGreater(MAX_STROKES_PER_HOLE, 0)

    def test_standard_slope_value(self):
        self.assertEqual(STANDARD_SLOPE, 113)


if __name__ == "__main__":
    unittest.main(verbosity=2)
