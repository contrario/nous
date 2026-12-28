"""Shim for the YAML/TOML agent migrator, which moved to
nous_migrate_config (PKG001, seat S475). This file is not declared in
pyproject py-modules: no wheel ships the import name migrate, which the
distribution sqlalchemy-migrate also uses. It keeps
"python3 migrate.py <path>" working in a checkout.
"""
from nous_migrate_config import (
    Any, Optional, Path, annotations, re, sys,
    config_to_soul, detect_model_name, detect_tier, extract_tools,
    load_agent_config, main, migrate_directory, migrate_file,
)

__all__ = [
    "Any", "Optional", "Path", "annotations", "re", "sys",
    "config_to_soul", "detect_model_name", "detect_tier", "extract_tools",
    "load_agent_config", "main", "migrate_directory", "migrate_file",
]

if __name__ == "__main__":
    sys.exit(main())
