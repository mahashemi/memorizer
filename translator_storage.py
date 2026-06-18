"""
Persistence helpers: JSON load/save and logging setup.
"""
import sys
import json
import time
import logging
from pathlib import Path

from translator_config import LOG_DIR

logger = logging.getLogger("translator")


# ── Logging ───────────────────────────────────────────────────────────────────

def setup_logging(model: str) -> None:
    """Configure file (DEBUG) and console (WARNING) logging for the session."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    ts       = time.strftime("%Y%m%d_%H%M%S")
    log_file = LOG_DIR / f"translator_{ts}_{model.replace(':', '-')}.log"

    logger.setLevel(logging.DEBUG)

    if not logger.handlers:
        fh = logging.FileHandler(log_file, encoding="utf-8")
        fh.setLevel(logging.DEBUG)
        fh.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
        logger.addHandler(fh)

        ch = logging.StreamHandler(sys.stdout)
        ch.setLevel(logging.WARNING)
        ch.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))
        logger.addHandler(ch)

    logger.info("Session start | model=%s | log=%s", model, log_file)
    print(f"  Log -> {log_file}")


# ── JSON I/O ──────────────────────────────────────────────────────────────────

def load_output(path: Path) -> dict:
    """Load an existing output JSON, returning an empty dict on any error."""
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            logger.warning("Could not load %s: %s", path, exc)
    return {}


def save_output(data: dict, path: Path) -> None:
    """Write `data` to `path` as pretty-printed JSON (UTF-8, no ASCII escaping)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=4),
        encoding="utf-8",
    )


# ── Section-map sidecar ───────────────────────────────────────────────────────
# Maps raw heading text → Arabic JSON section key.
# Persisted alongside the output JSON so resume runs reuse the same key
# without re-translating headings (which can produce different text each run).

def _sidecar(out_path: Path) -> Path:
    return out_path.with_name(out_path.stem + ".headings.json")


def load_section_map(out_path: Path) -> dict:
    """Return the persisted heading→key map for `out_path`, or {} if absent."""
    p = _sidecar(out_path)
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_section_map(section_map: dict, out_path: Path) -> None:
    """Persist `section_map` next to `out_path` (no-op when map is empty)."""
    if not section_map:
        return
    p = _sidecar(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(section_map, ensure_ascii=False, indent=2), encoding="utf-8")
