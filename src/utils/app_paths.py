"""User-writable locations for application data (~/.laporan_generator).

Single source of truth so database, backups, stored templates, and logs all
live in one predictable place on every OS.
"""

from pathlib import Path

APP_DATA_DIR = Path.home() / ".laporan_generator"
DEFAULT_DB_PATH = APP_DATA_DIR / "laporan_generator.db"
BACKUP_DIR = APP_DATA_DIR / "backups"
TEMPLATE_DIR = APP_DATA_DIR / "templates"
LOG_DIR = APP_DATA_DIR / "logs"
