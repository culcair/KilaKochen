"""
Zentrale Versionsverwaltung für KilaKochen.
 Liest die Version aus pyproject.toml (PEP 621).
"""
import importlib.metadata

try:
    __version__ = importlib.metadata.version("kilakochen")
except importlib.metadata.PackageNotFoundError:
    # Fallback für Entwicklung ohne installiertes Paket
    __version__ = "1.5.0"
