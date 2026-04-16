from datetime import date

from fastapi import HTTPException


def calculate_price_per_100(price: float, amount: float, unit: str) -> float | None:
    """Berechnet den Preis pro 100g, 100ml oder pro Stück."""
    if amount <= 0 or price < 0:
        return None
    match unit:
        case "g" | "ml":
            return round(price / amount * 100, 4)
        case "kg" | "L":
            return round(price / amount / 10, 4)
        case "Stück":
            return round(price / amount, 4)
        case _:
            return None


def price_per_100_label(unit: str) -> str:
    match unit:
        case "ml" | "L":
            return "€/100ml"
        case "Stück":
            return "€/Stück"
        case _:
            return "€/100g"


def format_price(value: float) -> str:
    return f"{value:.2f} €"


def format_price_per_100(value: float | None, unit: str) -> str:
    if value is None:
        return "–"
    return f"{value:.4f} {price_per_100_label(unit)}"


def parse_purchase_date(date_str: str | None) -> date | None:
    """Validiert und parsed ein Datum im ISO-Format (YYYY-MM-DD)."""
    try:
        return date.fromisoformat(date_str) if date_str else None
    except ValueError:
        raise HTTPException(
            status_code=422, detail="Ungültiges Datumsformat. Erwartet: YYYY-MM-DD"
        )
