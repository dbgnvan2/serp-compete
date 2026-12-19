"""C1 / SC-3 — AI Answer Share-of-Voice vs Competitors.

Purpose: When someone asks the AI engines a category question, whose brand and sources
         come back — the client's or its competitors'? This CONSUMES serp-discover's
         AI-visibility export (brand_mentions + ai_citations + answer_sentiment) and
         computes per-engine mention/citation share + per-competitor sentiment. It does
         NOT probe any engine (the single AI-probe runner lives in serp-discover) — it
         adds only the comparative layer, from the competitors already in scope.
Spec:    suite_enhancement_spec_v1.md#C1 (SC-3) — see compete-spec.md#C1.
Tests:   tests/test_sov_analyzer.py

Design notes:
    * Pure over the stored export — adding/removing a competitor recomputes shares from
      the SAME file, no re-probe (SC-3.3).
    * Consumer selection contract (locked in Phase 0): pick the newest export whose
      data_available is true by its in-file source_run_ts, never by filename.
    * Per-competitor sentiment uses only that competitor's own answer_sentiment rows
      (SC-3.4) — sentiment is aggregated per (engine, brand), never globally.
    * Shares within an engine sum to ~100% (entities not matched to the client or a
      tracked competitor fall into "other") — SC-3.1.
"""
from __future__ import annotations

import glob
import json
import os
import re
from typing import Any, Dict, List, Optional

from src import config_io

POLARITY_SCORE = {"positive": 1.0, "neutral": 0.0, "negative": -1.0}


def _norm(name: Any) -> str:
    return re.sub(r"\s+", " ", str(name or "").strip()).lower()


# ---------------------------------------------------------------------------
# Locate + load the export (honours the Phase-0 selection contract)
# ---------------------------------------------------------------------------

def find_av_export(project_root: str, config: Dict[str, Any]) -> Optional[str]:
    """Return the path to the AI-visibility export to consume, or None.

    Precedence: explicit `sov.export_path`; else auto-discover
    `ai_visibility_export_*.json` in the repo root and in a sibling
    serp-discover's reports folder (its `files.reports_dir`), choosing the newest export whose `data_available` is
    true by its in-file `source_run_ts` (falling back to the newest file).
    """
    sov_cfg = config.get("sov", {}) or {}
    explicit = sov_cfg.get("export_path")
    if explicit and os.path.exists(explicit):
        return explicit
    candidates = glob.glob(os.path.join(project_root, "ai_visibility_export_*.json"))
    candidates += glob.glob(os.path.join(
        config_io.discover_reports_dir(
            os.path.join(project_root, "..", "serp-discover")),
        "ai_visibility_export_*.json"))
    if not candidates:
        return None
    available: List[tuple] = []
    newest_path, newest_mtime = None, -1.0
    for path in candidates:
        mtime = os.path.getmtime(path)
        if mtime > newest_mtime:
            newest_path, newest_mtime = path, mtime
        data = load_av_export(path)
        if data and data.get("data_available") and data.get("source_run_ts"):
            available.append((data["source_run_ts"], path))
    if available:
        return max(available)[1]
    return newest_path


def load_av_export(path: Optional[str]) -> Optional[Dict[str, Any]]:
    """Load the export JSON; None on missing/unreadable file (never raises)."""
    if not path or not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (ValueError, OSError):
        return None


# ---------------------------------------------------------------------------
# Share-of-voice computation (pure)
# ---------------------------------------------------------------------------

def _classify(is_client: bool, domain: Optional[str], competitor_domains: set) -> str:
    if is_client:
        return "client"
    if domain and domain.lower() in competitor_domains:
        return "competitor"
    return "other"


def compute_sov(export: Optional[Dict[str, Any]], competitor_domains: List[str],
                snapshot_date: str, competitor_brands: Optional[List[str]] = None) -> Dict[str, Any]:
    """Per-engine mention/citation share + per-competitor sentiment from the export.

    Returns {data_available, rows, gaps}. `rows` are per (engine, entity) with a
    mention or citation share (entity_type 'brand' or 'domain'); `gaps` are the
    "cited-but-you're-not" list (a competitor domain an engine cites while the client
    is absent). data_available False (empty rows) when the export is missing/empty.

    A mentioned competitor is matched by its brand→domain (from citations) OR directly
    by `competitor_brands` (its display name) — so a competitor that's mentioned but
    never cited is still classified 'competitor', not hidden in "other".
    """
    if not export or not export.get("data_available"):
        return {"data_available": False, "rows": [], "gaps": [],
                "unmeasured_engines": [], "engine_coverage": []}

    competitor_set = {_norm_domain(d) for d in (competitor_domains or [])}
    competitor_brand_set = {_norm(b) for b in (competitor_brands or []) if _norm(b)}
    # C-M-17: the export carries DISPLAY names ("Jericho Counselling") and
    # `competitor_brands` carries derived tokens ("jericho"), so an exact-set test
    # missed every mentioned-but-not-cited rival and dropped it into "other" — where
    # the report filters it out, leaving the client's 25% printed with no visible 75%.
    # Matching the export brand through the SAME derivation makes the two meet.
    try:
        from src.brand_utils import derive_brand_name
    except ImportError:  # pragma: no cover - standalone use
        derive_brand_name = None

    def _is_competitor_brand(normalised_brand: str, raw_brand: Any) -> bool:
        if normalised_brand in competitor_brand_set:
            return True
        if derive_brand_name is None:
            return False
        derived = _norm(derive_brand_name(str(raw_brand or "").replace(" ", "")))
        if derived and derived in competitor_brand_set:
            return True
        # …and the other direction: a token that is a word of the display name.
        return any(token and token in normalised_brand
                   for token in competitor_brand_set if len(token) >= 3)
    mentions = export.get("brand_mentions", []) or []
    citations = export.get("ai_citations", []) or []
    sentiment = export.get("answer_sentiment", []) or []
    engines = export.get("engines", []) or []

    # brand -> registrable-ish domain (from citations, which carry both)
    brand_to_domain: Dict[str, str] = {}
    for c in citations:
        if c.get("brand") and c.get("domain"):
            brand_to_domain.setdefault(_norm(c["brand"]), _norm_domain(c["domain"]))

    # per-competitor sentiment: aggregate polarity per (engine, brand) — SC-3.4
    sent_agg: Dict[tuple, List[float]] = {}
    for s in sentiment:
        key = (s.get("engine"), _norm(s.get("brand")))
        bucket = sent_agg.setdefault(key, [0.0, 0])
        bucket[0] += POLARITY_SCORE.get(_norm(s.get("polarity")), 0.0)
        bucket[1] += 1

    rows: List[Dict[str, Any]] = []
    gaps: List[Dict[str, Any]] = []
    unmeasured: List[str] = []
    engine_coverage: List[Dict[str, Any]] = []
    for engine in engines:
        eng_mentions = [m for m in mentions if m.get("engine") == engine]
        # Chunk X (D-C-05 / D-C-11 downstream): Tool 1 writes brand_mention rows
        # for an engine that answered nothing — a skipped or failed engine — and
        # those rows carry `questions_total: 0`. Computing shares over them
        # published "0% mention share, presence 0.0" for that engine, which
        # reads as "we asked and nobody mentioned you" when nothing was asked.
        # An engine is measured only if it reports a positive question count.
        # An engine with a positive count and no mentions keeps its rows: that
        # IS a measured absence, and it is a finding.
        # Three states, not two. An engine with no brand-mention rows at all is
        # NOT the same as one that reported answering nothing: from the export
        # alone, "10 questions asked and no brand matched the gazetteer" and
        # "this engine never ran" are indistinguishable. Recording that as
        # measured-with-0-questions would be a row contradicting itself, so it
        # is stored as unknown (NULL) and the report says coverage is unknown
        # rather than naming the engine as unmeasured.
        if not eng_mentions:
            measured = None
            engine_questions = None
        else:
            engine_questions = max(
                int(m.get("questions_total") or 0) for m in eng_mentions)
            measured = engine_questions > 0
        engine_coverage.append({"engine": engine,
                                "questions_total": engine_questions,
                                "measured": measured})
        if measured is False:
            unmeasured.append(engine)
            # Its citations go too: an engine that answered nothing cannot have
            # cited anything, and publishing the citations alone would put a
            # share in the report for a run that did not happen.
            continue
        eng_citations = [c for c in citations if c.get("engine") == engine]
        total_mentions = sum(int(m.get("mention_count") or 0) for m in eng_mentions)
        total_cites = sum(int(c.get("cite_count") or 0) for c in eng_citations)
        client_cited = any(c.get("is_client") for c in eng_citations)

        for m in eng_mentions:
            nb = _norm(m.get("brand"))
            domain = brand_to_domain.get(nb)
            if m.get("is_client"):
                category = "client"
            elif (domain and domain in competitor_set) or _is_competitor_brand(nb, m.get("brand")):
                category = "competitor"       # matched by cited domain OR brand name
            else:
                category = "other"
            count = int(m.get("mention_count") or 0)
            qt = int(m.get("questions_total") or 0)
            s = sent_agg.get((engine, nb))
            rows.append({
                "engine": engine, "snapshot_date": snapshot_date, "entity": m.get("brand"),
                "entity_type": "brand", "is_client": bool(m.get("is_client")), "category": category,
                "mention_share": round(100.0 * count / total_mentions, 2) if total_mentions else 0.0,
                "citation_share": None,
                # None, not 0.0: without a question count there is no rate, and
                # 0.0 asserts "named in none of the answers" (Chunk X).
                "presence_rate": round(count / qt, 3) if qt else None,
                "avg_sentiment": round(s[0] / s[1], 3) if s and s[1] else None,
            })

        for c in eng_citations:
            domain = _norm_domain(c.get("domain"))
            category = _classify(bool(c.get("is_client")), domain, competitor_set)
            count = int(c.get("cite_count") or 0)
            # A "cited but you're not" gap = a competitor domain this engine cites while
            # the client is absent. Computed ONCE here (persisted on the row); the report
            # reads the flag rather than re-deriving it, so the two can't drift.
            cited_gap = category == "competitor" and not client_cited
            rows.append({
                "engine": engine, "snapshot_date": snapshot_date, "entity": c.get("domain"),
                "entity_type": "domain", "is_client": bool(c.get("is_client")), "category": category,
                "mention_share": None,
                "citation_share": round(100.0 * count / total_cites, 2) if total_cites else 0.0,
                "presence_rate": None, "avg_sentiment": None, "cited_gap": cited_gap,
            })
            if cited_gap:
                gaps.append({"engine": engine, "domain": c.get("domain"), "cite_count": count})

    # `unmeasured_engines` is additive: a consumer that ignores it behaves as
    # before. It exists so the report can say "perplexity: not measured (0
    # answers)" rather than leave the engine out silently, which is the same
    # N-of-M surfacing rule the rest of the run follows (P2).
    return {"data_available": True, "rows": rows, "gaps": gaps,
            "unmeasured_engines": unmeasured,
            "engine_coverage": engine_coverage}


def _norm_domain(domain: Any) -> str:
    """Lower-cased, www-stripped domain — matches serp-discover's citation domain form."""
    from src.brand_utils import normalise_domain
    return normalise_domain(domain)
