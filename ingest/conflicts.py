"""TAKE-HOME (Step 6): pre-publish conflict scan.

Two ACTIVE documents conflict when they have the same rule-bearing doc_type
(loyalty_terms, brand_standard or rate_policy; FAQ and OpenAPI numbering is not a rule), contain a section
with the same number (e.g. "5.2"), their scopes overlap (one is GLOBAL/ALL or both
are the same region/brand) and the later document does NOT declare that section
in its `overrides:` front-matter key.

Return one tuple per conflict: (section_id_a, section_id_b), where a section id
looks like "loyalty-terms#5.2".
"""
from rag.chunk import sections
from rag.docs import Doc

RULE_TYPES = {"loyalty_terms", "brand_standard", "rate_policy"}


def _scope_overlap(a: Doc, b: Doc) -> bool:
    ba, bb = a.meta.get("brand", ""), b.meta.get("brand", "")
    ra, rb = a.meta.get("region", ""), b.meta.get("region", "")
    brand_ok = ba == bb or "ALL" in (ba, bb)
    region_ok = ra == rb or "GLOBAL" in (ra, rb)
    return brand_ok and region_ok


def _override_ids(doc: Doc) -> set[str]:
    return {t.strip() for t in (doc.meta.get("overrides") or "").split(",") if t.strip()}


def scan_conflicts(docs: list[Doc]) -> list[tuple[str, str]]:
    live = [d for d in docs if d.status == "active" and d.meta.get("doc_type") in RULE_TYPES]
    sec_ids = {d.slug: {num: f"{d.slug}#{num}" for num, _, _ in sections(d)} for d in live}
    found: list[tuple[str, str]] = []
    for i, a in enumerate(live):
        for b in live[i + 1:]:
            if a.meta.get("doc_type") != b.meta.get("doc_type"):
                continue
            if not _scope_overlap(a, b):
                continue
            shared = set(sec_ids[a.slug]) & set(sec_ids[b.slug])
            if not shared:
                continue
            later, earlier = (b, a) if (a.meta.get("effective_from", ""), a.slug) <= (
                b.meta.get("effective_from", ""), b.slug) else (a, b)
            declared = _override_ids(later)
            for num in shared:
                if f"{earlier.slug}#{num}" in declared:
                    continue
                pair = (sec_ids[a.slug][num], sec_ids[b.slug][num])
                found.append(pair if pair[0] < pair[1] else (pair[1], pair[0]))
    return found
