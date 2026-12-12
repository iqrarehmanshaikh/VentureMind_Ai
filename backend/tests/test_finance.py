from app.tools.finance import calculate_break_even


def test_break_even_rounds_up_to_first_whole_unit():
    result = calculate_break_even(1000, 50, 20)
    assert result == {"contribution_margin": 30, "break_even_units": 34, "break_even_revenue": 1666.67}


def test_break_even_handles_nonpositive_contribution():
    result = calculate_break_even(1000, 10, 10)
    assert result["break_even_units"] is None
    assert result["break_even_revenue"] is None
