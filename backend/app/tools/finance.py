"""Deterministic financial calculations used by analyst agents."""

def calculate_break_even(fixed_costs: float, selling_price: float, variable_cost: float) -> dict:
    contribution = selling_price - variable_cost
    if contribution <= 0:
        return {"contribution_margin": round(contribution, 2), "break_even_units": None, "break_even_revenue": None}
    units = fixed_costs / contribution
    return {"contribution_margin": round(contribution, 2), "break_even_units": int(units) if units.is_integer() else int(units) + 1,
            "break_even_revenue": round(units * selling_price, 2)}
