"""
utils/helpers.py
Shared helper functions for BarcExp
"""
from datetime import date
from decimal import Decimal


def calculate_shelf_life(mfg_date: date, exp_date: date, inward_date: date) -> float:
    """
    Shelf life % = (ExpiryDate - InwardDate) / (ExpiryDate - ProductionDate) * 100
    Returns 0 if denominator is zero or invalid dates.
    """
    try:
        denom = (exp_date - mfg_date).days
        if denom <= 0:
            return 0.0
        numer = (exp_date - inward_date).days
        return round((numer / denom) * 100, 2)
    except Exception:
        return 0.0


def format_date(d) -> str:
    """Safe date formatter."""
    if d is None:
        return ""
    if isinstance(d, str):
        return d
    return d.strftime("%d-%b-%Y")


def shelf_life_color(pct: float, threshold: float) -> str:
    """Return emoji indicator for shelf life status."""
    if pct >= threshold:
        return "🟢"
    elif pct >= threshold * 0.5:
        return "🟡"
    else:
        return "🔴"
