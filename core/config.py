"""Load and resolve Your Daily Me configuration, manifests, and paths."""

from __future__ import annotations

import datetime
import os
from pathlib import Path
from typing import Any, cast

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent

VALID_ADAPTER_ROLES = ("writer", "voice", "publish", "schedule")

ORDINAL_WORDS = {
    1: "first",
    2: "second",
    3: "third",
    4: "fourth",
    5: "fifth",
    6: "sixth",
    7: "seventh",
    8: "eighth",
    9: "ninth",
    10: "tenth",
    11: "eleventh",
    12: "twelfth",
    13: "thirteenth",
    14: "fourteenth",
    15: "fifteenth",
    16: "sixteenth",
    17: "seventeenth",
    18: "eighteenth",
    19: "nineteenth",
    20: "twentieth",
    21: "twenty-first",
    22: "twenty-second",
    23: "twenty-third",
    24: "twenty-fourth",
    25: "twenty-fifth",
    26: "twenty-sixth",
    27: "twenty-seventh",
    28: "twenty-eighth",
    29: "twenty-ninth",
    30: "thirtieth",
    31: "thirty-first",
}


def load_dotenv(path: Path | None = None) -> None:
    env_path = path if path is not None else REPO_ROOT / ".env"
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export ") :].lstrip()
        key, _, val = line.partition("=")
        key = key.strip()
        val = val.strip()
        if not key:
            continue
        if len(val) >= 2 and val[0] in ("'", '"'):
            q = val[0]
            end = val.find(q, 1)
            if end != -1 and (end == len(val) - 1 or val[end + 1 :].lstrip().startswith("#")):
                val = val[1:end]
        elif " #" in val:
            val = val.split(" #", 1)[0].rstrip()
        os.environ.setdefault(key, val)


def load_yaml(path: Path) -> dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        data: Any = yaml.safe_load(f) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{path} must be a YAML mapping")
    return cast(dict[str, Any], data)


def load_show_config(config_path: str | Path = "my/show.yaml") -> dict[str, Any]:
    p = Path(config_path)
    if not p.is_absolute():
        p = REPO_ROOT / p
    if not p.exists():
        raise FileNotFoundError(f"Show config not found at {p}. Copy my.example/ to my/ or run the setup skill.")
    cfg = load_yaml(p)
    for key in ("show", "adapters", "segments"):
        if key not in cfg:
            raise ValueError(f"{p} is missing required top-level key: '{key}'")
    cfg["_config_path"] = str(p)
    cfg["_my_dir"] = str(p.parent)
    return cfg


def resolve_path(path_str: str, base_dir: Path | None = None) -> Path:
    p = Path(path_str)
    if p.is_absolute():
        return p
    if base_dir is not None and (base_dir / p).exists():
        return (base_dir / p).resolve()
    return (REPO_ROOT / p).resolve()


def load_segment_manifest(name: str) -> dict[str, Any]:
    seg_dir = REPO_ROOT / "segments" / name
    manifest_path = seg_dir / "manifest.yaml"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Segment '{name}' not found at {manifest_path}")
    m = load_yaml(manifest_path)
    m["_dir"] = str(seg_dir)
    return m


def load_adapter_manifest(role: str, name: str) -> dict[str, Any]:
    if role not in VALID_ADAPTER_ROLES:
        raise ValueError(f"Invalid adapter role '{role}'; expected one of {VALID_ADAPTER_ROLES}")
    ad_dir = REPO_ROOT / "adapters" / role / name
    manifest_path = ad_dir / "manifest.yaml"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Adapter '{role}/{name}' not found at {manifest_path}")
    m = load_yaml(manifest_path)
    m["_dir"] = str(ad_dir)
    return m


def discover_segments() -> list[dict[str, Any]]:
    seg_root = REPO_ROOT / "segments"
    if not seg_root.exists():
        return []
    out: list[dict[str, Any]] = []
    for p in sorted(seg_root.iterdir()):
        if p.is_dir() and (p / "manifest.yaml").exists():
            out.append(load_segment_manifest(p.name))
    return out


def discover_adapters() -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {r: [] for r in VALID_ADAPTER_ROLES}
    ad_root = REPO_ROOT / "adapters"
    if not ad_root.exists():
        return out
    for role in VALID_ADAPTER_ROLES:
        role_dir = ad_root / role
        if not role_dir.exists():
            continue
        for p in sorted(role_dir.iterdir()):
            if p.is_dir() and (p / "manifest.yaml").exists():
                out[role].append(load_adapter_manifest(role, p.name))
    return out


def format_date_vars(day_iso: str) -> dict[str, str]:
    d = datetime.date.fromisoformat(day_iso)
    return {
        "iso": day_iso,
        "weekday": d.strftime("%A"),
        "month": d.strftime("%B"),
        "day": str(d.day),
        "day_ordinal": ORDINAL_WORDS.get(d.day, str(d.day)),
        "year": str(d.year),
    }


def render_ritual(template: str, day_iso: str, show_name: str) -> str:
    v = format_date_vars(day_iso)
    v["show_name"] = show_name
    return template.format(**v)
