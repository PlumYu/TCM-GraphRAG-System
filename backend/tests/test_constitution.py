"""Exhaustive boundary-value tests for constitution scoring (TEST-02).

Covers all 9 constitution types in pro (60-question) and simple (9-question)
modes, plus error cases. Pure function tests -- no mocking needed.
"""

import pytest

from app.services.constitution import ConstitutionResult, calculate_constitution

# ===== Helper =====


def _make_answers(ids: list[int], target_raw: int) -> dict[str, int]:
    """Distribute target_raw across question IDs (max 5 per question).

    Sets all IDs to 1 first, then increments to reach target_raw.
    This ensures the scoring function sees every question answered.
    """
    n = len(ids)
    answers: dict[str, int] = {str(qid): 1 for qid in ids}
    extra = target_raw - n  # points to distribute above baseline
    for qid in ids:
        if extra <= 0:
            break
        add = min(4, extra)  # max increment per question (1+4=5)
        answers[str(qid)] = 1 + add
        extra -= add
    return answers


def _score_for(raw: int, n: int) -> float:
    """Calculate expected conversion score."""
    return (raw - n) / (n * 4) * 100


# ==========================================================================
# PRO MODE (60 questions) -- conversion formula: (raw - n) / (n * 4) * 100
# Confirmed >= 40, Tendency >= 30, None < 30
# ==========================================================================


@pytest.mark.unit
class TestProModeQiXu:
    """气虚质 (n=8, IDs 1-8)."""

    IDS = [1, 2, 3, 4, 5, 6, 7, 8]
    N = 8

    def test_all_max_score_confirmed(self):
        """Test 1: All answers 5 -> score=100 -> confirmed."""
        answers = {str(i): 5 for i in self.IDS}
        result = calculate_constitution("pro", answers)
        assert "气虚质" in result.constitutions
        assert result.scores is not None
        assert result.scores["气虚质"] == 100.0

    def test_boundary_confirmed_at_raw_21(self):
        """Test 2: raw=21 -> score=40.625 -> confirmed (>= 40)."""
        answers = _make_answers(self.IDS, 21)
        result = calculate_constitution("pro", answers)
        assert "气虚质" in result.constitutions
        assert result.scores is not None
        assert result.scores["气虚质"] == pytest.approx(40.625)

    def test_boundary_tendency_at_raw_20(self):
        """Test 3: raw=20 -> score=37.5 -> tendency (30-39.x)."""
        answers = _make_answers(self.IDS, 20)
        result = calculate_constitution("pro", answers)
        assert "倾向气虚质" in result.constitutions
        assert result.scores is not None
        assert result.scores["气虚质"] == pytest.approx(37.5)

    def test_boundary_no_constitution_at_raw_17(self):
        """Test 4: raw=17 -> score=28.125 -> no constitution."""
        answers = _make_answers(self.IDS, 17)
        result = calculate_constitution("pro", answers)
        assert "气虚质" not in result.constitutions
        assert "倾向气虚质" not in result.constitutions
        assert result.scores is not None
        assert result.scores["气虚质"] == pytest.approx(28.125)


@pytest.mark.unit
class TestProModeYangXu:
    """阳虚质 (n=7, IDs 9-15)."""

    IDS = [9, 10, 11, 12, 13, 14, 15]
    N = 7

    def test_confirmed_at_raw_19(self):
        """Test 5: raw=19 -> score=42.86 -> confirmed."""
        answers = _make_answers(self.IDS, 19)
        result = calculate_constitution("pro", answers)
        assert "阳虚质" in result.constitutions
        assert result.scores is not None
        expected = _score_for(19, 7)
        assert result.scores["阳虚质"] == pytest.approx(expected)

    def test_tendency_at_raw_16(self):
        """raw=16 -> score=32.14 -> tendency."""
        answers = _make_answers(self.IDS, 16)
        result = calculate_constitution("pro", answers)
        assert "倾向阳虚质" in result.constitutions


@pytest.mark.unit
class TestProModeShiRe:
    """湿热质 (n=6, IDs 32-37)."""

    IDS = [32, 33, 34, 35, 36, 37]
    N = 6

    def test_confirmed_at_raw_16(self):
        """Test 6: raw=16 -> score=41.67 -> confirmed."""
        answers = _make_answers(self.IDS, 16)
        result = calculate_constitution("pro", answers)
        assert "湿热质" in result.constitutions
        assert result.scores is not None
        expected = _score_for(16, 6)
        assert result.scores["湿热质"] == pytest.approx(expected)


@pytest.mark.unit
class TestProModeTeBing:
    """特禀质 (n=6, IDs 52-57)."""

    IDS = [52, 53, 54, 55, 56, 57]
    N = 6

    def test_tendency_at_raw_14(self):
        """Test 7: raw=14 -> score=33.33 -> tendency."""
        answers = _make_answers(self.IDS, 14)
        result = calculate_constitution("pro", answers)
        assert "倾向特禀质" in result.constitutions
        assert result.scores is not None
        expected = _score_for(14, 6)
        assert result.scores["特禀质"] == pytest.approx(expected)


@pytest.mark.unit
class TestProModePingHe:
    """平和质 special logic (n=3, IDs 58-60)."""

    def test_pinghe_confirmed(self):
        """Test 8: pinghe score >= 60 and no biased >= 30 -> '平和质'."""
        # Pinghe answers: {58:4, 59:4, 60:4} -> raw=12, score=75
        # All other questions default to 1 -> score=0 for biased types
        answers = {"58": 4, "59": 4, "60": 4}
        result = calculate_constitution("pro", answers)
        assert "平和质" in result.constitutions
        assert result.scores is not None
        assert result.scores["平和质"] == pytest.approx(75.0)

    def test_pinghe_blocked_by_biased(self):
        """Test 9: pinghe >= 60 but biased type >= 30 -> NOT '平和质'."""
        # Pinghe high + qi_xu high enough for tendency (>= 30)
        answers = {"58": 4, "59": 4, "60": 4}
        # Add qi_xu answers for score >= 30: raw=18 -> (18-8)/32*100=31.25
        for i in [1, 2, 3]:
            answers[str(i)] = 5
        answers["4"] = 3  # raw = 5+5+5+3 + 1*4 = 22. score=(22-8)/32*100=43.75
        result = calculate_constitution("pro", answers)
        assert "平和质" not in result.constitutions
        # qi_xu should be confirmed
        assert "气虚质" in result.constitutions

    def test_no_constitution_fallback(self):
        """Test 10: no constitution at all -> '基本平和'."""
        # All answers 1 -> all scores = 0 (including pinghe)
        answers = {"1": 1}  # Only partial, everything else defaults to 1
        result = calculate_constitution("pro", answers)
        assert result.constitutions == ["基本平和"]
        assert result.scores is not None
        # All scores should be 0
        for score in result.scores.values():
            assert score == pytest.approx(0.0)


@pytest.mark.unit
class TestProModeEdgeCases:
    """Pro mode edge cases."""

    def test_unanswered_defaults_to_1(self):
        """Test 11: Partial answers dict -> unanswered default to 1."""
        # Only answer qi_xu questions 1-4 with score 5, rest default to 1
        answers = {"1": 5, "2": 5, "3": 5, "4": 5}
        result = calculate_constitution("pro", answers)
        assert result.scores is not None
        # raw = 5*4 + 1*4 = 24, score = (24-8)/32*100 = 50.0
        assert result.scores["气虚质"] == pytest.approx(50.0)
        assert "气虚质" in result.constitutions

    def test_multiple_constitutions(self):
        """Test 12: Two types both >= 40 -> both confirmed."""
        # qi_xu (1-8) all 5 -> score=100
        # yang_xu (9-15) all 5 -> score=100
        answers = {}
        for i in range(1, 16):
            answers[str(i)] = 5
        result = calculate_constitution("pro", answers)
        assert "气虚质" in result.constitutions
        assert "阳虚质" in result.constitutions
        assert len(result.constitutions) >= 2


@pytest.mark.unit
class TestProModeRemainingTypes:
    """Cover all remaining constitution types not tested above."""

    def test_yin_xu_confirmed(self):
        """阴虚质 (n=8, IDs 16-23) confirmed."""
        answers = {str(i): 5 for i in range(16, 24)}
        result = calculate_constitution("pro", answers)
        assert "阴虚质" in result.constitutions

    def test_tan_shi_confirmed(self):
        """痰湿质 (n=8, IDs 24-31) confirmed."""
        answers = {str(i): 5 for i in range(24, 32)}
        result = calculate_constitution("pro", answers)
        assert "痰湿质" in result.constitutions

    def test_xue_yu_confirmed(self):
        """血瘀质 (n=7, IDs 38-44) confirmed."""
        answers = {str(i): 5 for i in range(38, 45)}
        result = calculate_constitution("pro", answers)
        assert "血瘀质" in result.constitutions

    def test_qi_yu_confirmed(self):
        """气郁质 (n=7, IDs 45-51) confirmed."""
        answers = {str(i): 5 for i in range(45, 52)}
        result = calculate_constitution("pro", answers)
        assert "气郁质" in result.constitutions


# ==========================================================================
# SIMPLE MODE (9 questions) -- threshold >= 3
# ==========================================================================


@pytest.mark.unit
class TestSimpleMode:
    """Simple mode (9-question) tests."""

    def test_single_type_triggered(self):
        """Test 13: Score >= 3 triggers constitution."""
        answers = {"101": 3}
        result = calculate_constitution("simple", answers)
        assert "气虚质" in result.constitutions
        assert result.scores is None

    def test_score_2_not_triggered(self):
        """Test 14: Score 2 does NOT trigger."""
        answers = {"101": 2}
        result = calculate_constitution("simple", answers)
        assert "气虚质" not in result.constitutions

    def test_multiple_types_triggered(self):
        """Test 15: Multiple types triggered."""
        answers = {"101": 4, "103": 3, "105": 5}
        result = calculate_constitution("simple", answers)
        assert "气虚质" in result.constitutions
        assert "阴虚质" in result.constitutions
        assert "湿热质" in result.constitutions
        assert len(result.constitutions) == 3

    def test_no_biased_q109_high_pinghe(self):
        """Test 16: No biased, q109 >= 4 -> '平和质'."""
        answers = {"101": 1, "102": 2, "109": 4}
        result = calculate_constitution("simple", answers)
        assert result.constitutions == ["平和质"]

    def test_no_biased_q109_low_unclear(self):
        """Test 17: No biased, q109 < 4 -> '体质特征不明显'."""
        answers = {"101": 1, "109": 3}
        result = calculate_constitution("simple", answers)
        assert result.constitutions == ["体质特征不明显"]

    def test_pinghe_only_if_no_biased(self):
        """Test 18: Pinghe check skipped if biased types found."""
        # 气虚质 triggered (101 >= 3), so 109 is irrelevant
        answers = {"101": 3, "109": 5}
        result = calculate_constitution("simple", answers)
        assert "气虚质" in result.constitutions
        assert "平和质" not in result.constitutions


# ==========================================================================
# ERROR CASES
# ==========================================================================


@pytest.mark.unit
class TestErrorCases:
    """Error handling tests."""

    def test_empty_answers_raises_value_error(self):
        """Test 19: Empty answers raises ValueError (D-06)."""
        with pytest.raises(ValueError, match="未收到有效的答题数据"):
            calculate_constitution("pro", {})

    def test_empty_answers_simple_raises_value_error(self):
        """Empty answers in simple mode also raises ValueError."""
        with pytest.raises(ValueError, match="未收到有效的答题数据"):
            calculate_constitution("simple", {})


# ==========================================================================
# RETURN TYPE VALIDATION
# ==========================================================================


@pytest.mark.unit
class TestReturnType:
    """Validate ConstitutionResult structure."""

    def test_pro_returns_scores_dict(self):
        """Pro mode result includes scores dict."""
        answers = {"1": 3}
        result = calculate_constitution("pro", answers)
        assert isinstance(result, ConstitutionResult)
        assert isinstance(result.scores, dict)
        assert len(result.scores) == 9  # 9 constitution types

    def test_simple_returns_none_scores(self):
        """Simple mode result has scores=None."""
        answers = {"101": 3}
        result = calculate_constitution("simple", answers)
        assert isinstance(result, ConstitutionResult)
        assert result.scores is None

    def test_result_is_frozen(self):
        """ConstitutionResult is immutable."""
        answers = {"1": 5}
        result = calculate_constitution("pro", answers)
        with pytest.raises(AttributeError):
            result.constitutions = ["test"]  # type: ignore[misc]
