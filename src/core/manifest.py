#!/usr/bin/env python3
"""
Unified Active Run Manifest Manager (`data/corpora/<corpus>/run_manifest.json`)

Maintains compact, content-addressed stage provenance (`ingest`, `build`, `enrich`,
`render`, `validate`) for each corpus. Writes only when dependency hashes, metrics,
edition, or validation status actually change so repeated no-op runs stay idempotent.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, Optional, Tuple, Union

from core.version import (
    REPO_ROOT,
    get_corpus_edition,
    get_engine_version,
    get_file_hash,
    get_git_info,
)

# Canonical alias -> (edition_key_in_pipeline_config, folder_under_data_corpora)
_CORPUS_ALIASES: Dict[str, Tuple[str, str]] = {
    "samhita": ("samhita", "samhita"),
    "aaranam": ("aaranam", "aaranam"),
    "samhita_aranyakam": ("samhita_aranyakam", "samhita_aranyakam"),
    "collection": ("collections", "collections"),
    "collections": ("collections", "collections"),
    "rik": ("rik", "Rik"),
    "purva": ("purvarchikam", "Rik"),
    "purvarchikam": ("purvarchikam", "Rik"),
    "uttara": ("uttararchikam", "Rik"),
    "uttararchikam": ("uttararchikam", "Rik"),
    "bhashyam": ("bhashyam", "bhashyam"),
    "kpully": ("kpully", "samhita"),
    "malayalam": ("kpully", "samhita"),
}


def resolve_corpus(corpus_name: str) -> Tuple[str, str]:
    """Return `(edition_key, folder_name)` for a corpus name or alias."""
    key = (corpus_name or "samhita").lower().strip()
    if key in _CORPUS_ALIASES:
        return _CORPUS_ALIASES[key]
    return key, corpus_name.strip()


def get_manifest_path(corpus_name: str, repo_root: Path = REPO_ROOT) -> Path:
    """Return `data/corpora/<folder>/run_manifest.json` for a corpus."""
    _, folder = resolve_corpus(corpus_name)
    return repo_root / "data" / "corpora" / folder / "run_manifest.json"


def compute_paths_sha256(
    paths: Iterable[Union[str, Path]],
    repo_root: Path = REPO_ROOT,
) -> Optional[str]:
    """Compute a deterministic combined SHA-256 across one or more existing files."""
    resolved = []
    for raw in paths:
        if not raw:
            continue
        p = Path(raw)
        if not p.is_absolute():
            p = repo_root / p
        if p.exists() and p.is_file():
            resolved.append(p)
    if not resolved:
        return None
    if len(resolved) == 1:
        return get_file_hash(resolved[0])

    h = hashlib.sha256()
    for p in sorted(resolved, key=lambda x: str(x).replace("\\", "/").lower()):
        try:
            rel = str(p.relative_to(repo_root)).replace("\\", "/")
        except ValueError:
            rel = str(p).replace("\\", "/")
        fhash = get_file_hash(p)
        if fhash:
            h.update(f"{rel}:{fhash}\n".encode("utf-8"))
    return h.hexdigest()


def _count_samams_safe(text: str) -> int:
    """Delegate samam counting to shared samam_utils when available."""
    try:
        src_dir = REPO_ROOT / "src"
        if str(src_dir) not in sys.path:
            sys.path.insert(0, str(src_dir))
        from samam_utils import count_samams

        return count_samams(text)
    except Exception:
        return text.count("॥") // 2 if "॥" in text else 0


def extract_ast_metrics(ast_data: Dict[str, Any]) -> Dict[str, int]:
    """Compute `{pathas, khandas, samas}` from a loaded Samhita/Aaranam/Collection AST."""
    supers = ast_data.get("supersections", ast_data.get("supersection", {}))
    if not isinstance(supers, dict):
        return {"pathas": 0, "khandas": 0, "samas": 0}
    pathas = len(supers)
    khandas = sum(
        len([k for k in ss.get("sections", {}).keys() if str(k).startswith("section_")])
        for ss in supers.values()
        if isinstance(ss, dict)
    )
    samas = 0
    for ss in supers.values():
        if not isinstance(ss, dict):
            continue
        for sec in ss.get("sections", {}).values():
            if not isinstance(sec, dict):
                continue
            for sub in sec.get("subsections", {}).values():
                if not isinstance(sub, dict):
                    continue
                mantras = sub.get("corrected-mantra_sets", [])
                for ms in mantras:
                    txt = ms.get("corrected-mantra", "")
                    cnt = _count_samams_safe(txt)
                    samas += cnt if cnt > 0 else 1
    return {"pathas": pathas, "khandas": khandas, "samas": samas}


def load_manifest(corpus_name: str, repo_root: Path = REPO_ROOT) -> Dict[str, Any]:
    """Load existing `run_manifest.json` if valid, otherwise return empty dict."""
    mpath = get_manifest_path(corpus_name, repo_root=repo_root)
    if not mpath.exists():
        return {}
    try:
        data = json.loads(mpath.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _rel_str(path: Optional[Union[str, Path]], repo_root: Path) -> Optional[str]:
    if not path:
        return None
    p = Path(path)
    if not p.is_absolute():
        return str(p).replace("\\", "/")
    try:
        return str(p.relative_to(repo_root)).replace("\\", "/")
    except ValueError:
        return str(p).replace("\\", "/")


def record_stage(
    corpus_name: str,
    stage: str,
    *,
    status: str = "DONE",
    hashes: Optional[Dict[str, Optional[str]]] = None,
    metrics: Optional[Dict[str, Any]] = None,
    extra: Optional[Dict[str, Any]] = None,
    top_extra: Optional[Dict[str, Any]] = None,
    repo_root: Path = REPO_ROOT,
    force_write: bool = False,
) -> Tuple[Path, bool]:
    """
    Record or update a stage inside `data/corpora/<corpus>/run_manifest.json`.

    Compares normalized stage hashes/metadata against the existing manifest and
    writes only if meaningful fields changed (or when upgrading legacy schema),
    preserving existing timestamps on identical re-runs.
    """
    edition_key, folder = resolve_corpus(corpus_name)
    mpath = repo_root / "data" / "corpora" / folder / "run_manifest.json"
    existing = load_manifest(corpus_name, repo_root=repo_root)

    had_legacy_bloat = any(k in existing for k in ("artifacts", "stage_status", "timestamp"))

    # Preserve non-legacy top-level state cleanly
    new_hashes: Dict[str, Optional[str]] = dict(existing.get("hashes") or {})
    clean_stage_hashes: Dict[str, str] = {}
    for hk, hv in (hashes or {}).items():
        if hv is not None:
            new_hashes[hk] = hv
            clean_stage_hashes[hk] = hv

    new_stages: Dict[str, Dict[str, Any]] = {}
    for sk, sv in (existing.get("stages") or {}).items():
        if isinstance(sv, dict):
            new_stages[sk] = dict(sv)

    prev_stage = dict(new_stages.get(stage) or {})
    prev_stage_at = prev_stage.pop("at", None)

    next_stage_cmp: Dict[str, Any] = {"status": status}
    for ek, ev in (extra or {}).items():
        if ev is not None:
            next_stage_cmp[ek] = ev
    if clean_stage_hashes:
        for hk, hv in clean_stage_hashes.items():
            next_stage_cmp[hk] = hv

    # Normalize relative paths inside stage extra if caller passed Path objects
    for ek, ev in list(next_stage_cmp.items()):
        if isinstance(ev, Path):
            next_stage_cmp[ek] = _rel_str(ev, repo_root)

    stage_changed = (next_stage_cmp != prev_stage)

    now_str = datetime.datetime.now().strftime("%d-%m-%Y %H:%M:%S")
    stage_payload = dict(next_stage_cmp)
    stage_payload["at"] = now_str if (stage_changed or not prev_stage_at) else prev_stage_at
    new_stages[stage] = stage_payload

    # Build canonical top-level manifest
    edition_val = get_corpus_edition(edition_key)
    git_info = get_git_info()
    engine_ver = get_engine_version()

    new_metrics = dict(existing.get("metrics") or {})
    if metrics:
        new_metrics.update(metrics)

    new_manifest: Dict[str, Any] = {
        "corpus": folder,
        "edition": edition_val,
    }
    if folder == "samhita":
        new_manifest["kpully_edition"] = get_corpus_edition("kpully")
    new_manifest["engine_version"] = engine_ver
    new_manifest["git_commit"] = git_info.get("commit", "unknown")
    new_manifest["updated_at"] = now_str if (stage_changed or had_legacy_bloat or not existing.get("updated_at")) else existing["updated_at"]
    new_manifest["hashes"] = new_hashes
    if new_metrics:
        new_manifest["metrics"] = new_metrics

    # Preserve validation summary fields if present or updated
    for vk in ("validation_status", "last_validated", "validation_summary", "golden_promoted_at"):
        if vk in existing:
            new_manifest[vk] = existing[vk]
    for tk, tv in (top_extra or {}).items():
        if tv is not None:
            new_manifest[tk] = tv

    new_manifest["stages"] = new_stages

    # Determine whether anything beyond volatile metadata changed
    def _without_ts(d: Dict[str, Any]) -> Dict[str, Any]:
        c = dict(d)
        c.pop("updated_at", None)
        c.pop("engine_version", None)
        c.pop("git_commit", None)
        return c

    content_changed = (
        had_legacy_bloat
        or stage_changed
        or _without_ts(existing) != _without_ts(new_manifest)
    )

    if not content_changed and not force_write:
        return mpath, False

    mpath.parent.mkdir(parents=True, exist_ok=True)
    mpath.write_text(json.dumps(new_manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return mpath, True


def is_stage_fresh(
    corpus_name: str,
    stage: str,
    dependency_hashes: Dict[str, Optional[str]],
    repo_root: Path = REPO_ROOT,
) -> bool:
    """Return True if stored stage succeeded and matches every non-None dependency hash."""
    manifest = load_manifest(corpus_name, repo_root=repo_root)
    st = (manifest.get("stages") or {}).get(stage)
    if not isinstance(st, dict):
        return False
    if st.get("status") not in ("DONE", "PASSED", "PROMOTED_TO_GOLDEN"):
        return False
    for hk, expected in dependency_hashes.items():
        if expected is None or st.get(hk) != expected:
            return False
    return True
