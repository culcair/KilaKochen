"""
Zentrale Datumsfunktionen für KilaKochen.

Diese Funktionen werden von mehreren Modulen verwendet und sind hier zentralisiert,
um Code-Duplizierung zu vermeiden (P1-10).
"""
from datetime import datetime, timedelta, date

try:
    from dateutil.parser import parse
except ImportError:
    # Fallback ohne dateutil
    def parse(date_string):
        """Einfache Parser-Funktion als Fallback."""
        return datetime.fromisoformat(date_string)


def get_date(raw_date: date | str | None) -> date:
    """
    Konvertiert verschiedene Dateiformate in ein date-Objekt.
    
    Args:
        raw_date: None, date-Objekt oder ISO-Format-String (z.B. "2025-12-14")
        
    Returns:
        date-Objekt (heute, wenn None oder ungültiger String)
    """
    if raw_date is None:
        return datetime.today().date()
    
    if isinstance(raw_date, date):
        return raw_date
    
    if isinstance(raw_date, str):
        try:
            return parse(raw_date).date()
        except (ValueError, TypeError, AttributeError):
            return datetime.today().date()
    
    return raw_date


def get_week(given_date: date, given_offset: int = 0) -> list[date]:
    """
    Berechnet die Wochentage (Mo-Fr) für eine gegebene Woche.
    
    Args:
        given_date: Referenzdatum (beliebiges Datum in der Woche)
        given_offset: Wochen-Offset (0 = aktuelle Woche, -1 = vorherige, +1 = nächste)
        
    Returns:
        Liste mit 5 date-Objekten (Montag bis Freitag)
    """
    weekday = given_date.isoweekday()
    # Der Start der Woche (Montag)
    start = (given_date - timedelta(days=weekday - 1)) + timedelta(weeks=given_offset)
    # Baue eine einfache Range (Mo-Fr = 5 Tage)
    dates = [start + timedelta(days=d) for d in range(5)]
    return dates
