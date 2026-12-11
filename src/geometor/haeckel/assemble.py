"""Deterministic source-first Book Codex assembler for Ernst Haeckel's *Kunstformen der Natur*.

Compiles 100% of ``docsrc/kunstformen_der_natur/`` strictly from
``resources/kunstformen_der_natur/`` on every ``publish assemble`` invocation:

- Book Root (``docsrc/kunstformen_der_natur/index.rst``, ``title-de.rst``, ``summary.rst``)
  plus all 11 container pages (10 Decades / *Lieferungen* + 1904 *Supplement-Heft*)
  declaratively synchronized from ``structure_map.json["collections"]`` via
  ``photon_platform.publish.folio_assemble.sync_collection_containers``.
- All canonical units (*Vorwort* / Preface, Plates 1–100 across Decades 1–10,
  and all 1904 *Supplement-Heft* sections) compiled across 4 synchronized tracks:

  - ``index.rst``: Direct-voice English translation wrapped from
    ``resources/kunstformen_der_natur/en/``, leading with the un-inverted true-color
    Adolf Giltsch plate (``.. picture:: <NNNN>.g1.jpg``) for every plate unit.
  - ``de.rst``: Verbatim German primary-source text compiled directly from
    visually vetted ``resources/kunstformen_der_natur/folios/<NNNN>.rst``
    transcriptions (or dignified archival BHL notices for any honestly flagged
    ``transcription_blocked: true`` folios), leading with the identical true-color
    plate image.
  - ``summary.rst``: Concise morphological and Promorphological symmetry synopsis
    wrapped from ``resources/kunstformen_der_natur/summaries/``.
  - ``notes.rst``: Scholarly taxonomic, geometric, and lithographic notes wrapped
    from ``resources/kunstformen_der_natur/notes/``, embedding exact companion
    3D ``.euclid-graphic`` SVGs on core Platonic Radiolaria plates plus a compact
    ``.. container:: provenance-colophon`` rendered via
    ``photon_platform.publish.folio_assemble.render_provenance_colophon``.

- Zero ``_stats.rst.inc`` files and zero dark-inversion of color plates
  (``publish_png: true``, ``invert_png: false`` on all 100 Adolf Giltsch plates).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any

try:
    from photon_platform.publish.folio_assemble import (
        NON_CONTENT_FOLIO_KINDS,
        FolioRecord,
        audit_edition_structure,
        is_blockquote,
        is_heading_block,
        is_structural_block,
        join_across_folio_boundary,
        render_provenance_colophon,
        should_merge_folio_boundary,
        sync_collection_containers,
    )
except ModuleNotFoundError:  # Fallback to sibling photon-platform/publish checkout
    _publish_src = Path(__file__).resolve().parents[5] / "photon-platform" / "publish" / "src"
    if _publish_src.is_dir() and str(_publish_src) not in sys.path:
        sys.path.insert(0, str(_publish_src))
    from photon_platform.publish.folio_assemble import (
        NON_CONTENT_FOLIO_KINDS,
        FolioRecord,
        audit_edition_structure,
        is_blockquote,
        is_heading_block,
        is_structural_block,
        join_across_folio_boundary,
        render_provenance_colophon,
        should_merge_folio_boundary,
        sync_collection_containers,
    )

EDITION_SLUG = "kunstformen_der_natur"
BOOK_DOCSRC = "kunstformen_der_natur"
GH_ORG = "geometor"
GH_REPO = "haeckel"
GH_BRANCH = "main"
GITHUB_BLOB_BASE = (
    f"https://github.com/{GH_ORG}/{GH_REPO}/blob/{GH_BRANCH}/resources/{EDITION_SLUG}/folios"
)
IA_WITNESS_BASE = "https://archive.org/details/KunstformenderN00Haec"

UNIT_TRACKS = "English: index | German: de | Summary: summary | Notes: notes"
ROOT_TRACKS = "English: index | German: title-de | Summary: summary"
PART_TRACKS = "English: index | Summary: summary"
PROVENANCE_MARKER = ".. container:: provenance-colophon"

_SOURCE_META_LINE_RE = re.compile(r"^:([a-zA-Z0-9_-]+):(?!`)\s*(.*)$")
_INLINE_FOLIO_RE = re.compile(r"^\.\.\s+folio::\b")
_FOOTNOTE_START_RE = re.compile(r"^\.\.\s+\[#([A-Za-z0-9_]+)\]\s+")
_FN_REF_RE = re.compile(r"\[#([A-Za-z0-9_]+)\]_")
_PROVENANCE_SPLIT_RE = re.compile(
    r"\n+(?:(?:Archival Folio Provenance|Folio Audit Trail & Scholarly Provenance)\n-+|"
    r"\.\.\s+container::\s+provenance-colophon\b)"
)
_TOCTREE_SPLIT_RE = re.compile(r"\n+\.\.\s+toctree::\b")

__all__ = [
    "BOOK_DOCSRC",
    "EDITION_SLUG",
    "GITHUB_BLOB_BASE",
    "IA_WITNESS_BASE",
    "PART_TRACKS",
    "PROVENANCE_MARKER",
    "ROOT_TRACKS",
    "UNIT_TRACKS",
    "assemble_all",
    "assemble_edition",
    "audit_kunstformen_structure",
    "compile_unit_de_rst",
    "default_repo_root",
    "main",
]


def default_repo_root() -> Path:
    """Return the root directory of the ``geometor/haeckel`` repository."""
    return Path(__file__).resolve().parents[3]


def _sha256_file(path: Path) -> str:
    """Return lowercase hexadecimal SHA-256 digest of ``path``."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_if_changed(path: Path, content: str, *, write: bool) -> bool:
    """Write ``content`` to ``path`` when changed and ``write`` is True."""
    existing = path.read_text(encoding="utf-8") if path.is_file() else None
    changed = existing != content
    if write and changed:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return changed


def _copy_if_changed(src: Path, dst: Path, *, write: bool) -> bool:
    """Copy ``src`` to ``dst`` byte-for-byte when bytes differ and ``write`` is True."""
    if not src.is_file():
        raise FileNotFoundError(f"Missing source asset: {src}")
    same = dst.is_file() and _sha256_file(src) == _sha256_file(dst)
    if not same and write:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    return not same


def _rst_overlined_h1(title: str) -> str:
    """Render an overlined and underlined RST H1 heading."""
    clean = " ".join(title.splitlines()).strip()
    bar = "=" * max(3, len(clean))
    return f"{bar}\n{clean}\n{bar}"


def _format_frontmatter(fields: list[tuple[str, str]]) -> str:
    """Render non-empty ``(key, value)`` pairs as RST field-list frontmatter."""
    return "\n".join(f":{k}: {v}" for k, v in fields if v)


def _split_source_meta_and_body(text: str) -> tuple[dict[str, str], str]:
    """Split optional leading ``:key: value`` lines without misparsing inline ``:math:`` roles."""
    lines = text.splitlines()
    meta: dict[str, str] = {}
    idx = 0
    while idx < len(lines):
        stripped = lines[idx].strip()
        if not stripped:
            idx += 1
            if meta:
                break
            continue
        m = _SOURCE_META_LINE_RE.match(stripped)
        if m:
            meta[m.group(1).strip()] = m.group(2).strip()
            idx += 1
            continue
        break
    while idx < len(lines) and not lines[idx].strip():
        idx += 1
    return meta, "\n".join(lines[idx:]).strip()


def _parse_folio_rst_safe(text: str) -> tuple[dict[str, str], list[str], list[str]]:
    """Parse a folio ``.rst`` cleanly into ``(meta, body_blocks, footnote_blocks)``."""
    meta, body = _split_source_meta_and_body(text)
    body_lines: list[str] = []
    fn_lines: list[str] = []
    in_footnotes = False
    for line in body.splitlines():
        if _FOOTNOTE_START_RE.match(line):
            in_footnotes = True
        if in_footnotes:
            fn_lines.append(line)
        else:
            body_lines.append(line)

    body_str = "\n".join(body_lines).strip()
    body_blocks = [b.rstrip() for b in re.split(r"\n\s*\n", body_str) if b.strip()]

    fn_str = "\n".join(fn_lines).strip()
    fn_blocks: list[str] = []
    if fn_str:
        matches = list(re.finditer(r"(?m)^\.\.\s+\[#[^\]]+\]\s+", fn_str))
        for pos, match in enumerate(matches):
            start = match.start()
            end = matches[pos + 1].start() if pos + 1 < len(matches) else len(fn_str)
            fn_blocks.append(fn_str[start:end].strip())

    return meta, body_blocks, fn_blocks


def _strip_inline_folio_directives(body: str) -> str:
    """Remove any stray inline ``.. folio::`` directive blocks from ``body``."""
    lines = body.splitlines()
    out: list[str] = []
    idx = 0
    n = len(lines)
    while idx < n:
        if _INLINE_FOLIO_RE.match(lines[idx].strip()):
            idx += 1
            while idx < n:
                nxt = lines[idx]
                if not nxt.strip():
                    idx += 1
                    break
                if nxt.startswith((" ", "\t")):
                    idx += 1
                    continue
                break
            continue
        out.append(lines[idx])
        idx += 1
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()


def _clean_prose_block(block: str) -> str:
    """Join soft-wrapped lines inside plain prose blocks cleanly without altering directives."""
    if is_structural_block(block) or is_blockquote(block):
        return block
    lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
    if len(lines) <= 1:
        return block.strip()
    joined = lines[0]
    for nxt in lines[1:]:
        if joined.endswith("-") and not joined.endswith("--"):
            joined = joined[:-1] + nxt
        else:
            joined = f"{joined} {nxt}"
    return joined


def _load_folio_json(folios_dir: Path, fid: str) -> dict[str, Any]:
    """Load ``<fid>.json`` from ``folios_dir`` if present."""
    jpath = folios_dir / f"{fid}.json"
    if not jpath.is_file():
        return {}
    return json.loads(jpath.read_text(encoding="utf-8"))


def _render_plate_picture_block(
    fname: str,
    *,
    alt_text: str,
    caption: str,
) -> str:
    """Render a full-color Adolf Giltsch ``.. picture::`` block without inversion."""
    clean_alt = " ".join(alt_text.split())
    clean_cap = " ".join(caption.split())
    return (
        f".. picture:: {fname}\n"
        f"   :alt: {clean_alt}\n"
        f"   :caption: {clean_cap}"
    )


def _render_blocked_folio_notice_de(fid: str, bhl_label: str) -> str:
    """Emit a dignified German-track archival notice for a deferred folio."""
    png_url = f"{GITHUB_BLOB_BASE}/{fid}.png"
    notes_url = f"{GITHUB_BLOB_BASE}/{fid}.notes.rst"
    return (
        ".. note::\n\n"
        f"   **Kunstformen der Natur, Folio {fid}** ({bhl_label}) — Die wörtliche "
        f"Transkription dieses Blattes ist zurückgestellt (``transcription_blocked: true``). "
        f"Vergleiche das Smithsonian/BHL-Digitalisat (`Internet Archive <{IA_WITNESS_BASE}>`_), "
        f"den Archiv-Scan (`{fid}.png <{png_url}>`_) sowie die paläographischen "
        f"Anmerkungen (`{fid}.notes.rst <{notes_url}>`_)."
    )


def _plate_lead_block(
    unit: dict[str, Any],
    *,
    lang: str,
) -> tuple[str | None, str | None]:
    """Return ``(picture_rst_block, filename)`` for a plate unit's main chromolithograph."""
    main_fid = str(unit.get("main_plate_folio") or "").strip()
    if not main_fid:
        return None, None
    fname = f"{main_fid}.g1.jpg"
    pnum = unit.get("plate_num")
    if lang == "de":
        base = str(unit.get("title_de") or f"Tafel {pnum}").strip()
        sub = str(unit.get("subtitle_de") or "").strip()
        label = f"{base}: {sub}" if sub else base
        cap = f"Ernst Haeckel, Kunstformen der Natur — {label} (Lithographie: Adolf Giltsch)."
    else:
        base = str(unit.get("title_en") or f"Plate {pnum}").strip()
        sub = str(unit.get("subtitle_en") or "").strip()
        label = f"{base}: {sub}" if sub else base
        cap = f"Ernst Haeckel, Art Forms in Nature — {label} (lithography by Adolf Giltsch)."
    return _render_plate_picture_block(fname, alt_text=label, caption=cap), fname


def compile_unit_de_rst(
    unit: dict[str, Any],
    folios_dir: Path,
    smap_folios: dict[str, Any] | None = None,
) -> tuple[str, list[str]]:
    """Deterministically compile ``de.rst`` for one unit from ``folios/<NNNN>.rst``.

    Args:
        unit: Unit metadata dictionary from ``structure_map.json["units"]``.
        folios_dir: Path to ``resources/kunstformen_der_natur/folios/``.
        smap_folios: Optional ``structure_map.json["folios"]`` mapping.

    Returns:
        Tuple of ``(rendered_rst, referenced_asset_filenames)``.
    """
    unit_path = str(unit["path"])
    order = int(unit["order"])
    canonical_id = str(unit["canonical_id"])
    title_de = str(unit["title_de"]).strip()
    subtitle_de = str(unit.get("subtitle_de") or "").strip()
    rubric_de = str(
        unit.get("rubric_de")
        or "Kunstformen der Natur (Leipzig und Wien, Bibliographisches Institut, 1899–1904)"
    ).strip()
    breadcrumb_de = str(unit.get("breadcrumb_de") or canonical_id).strip()
    folios: list[str] = [str(f) for f in unit["folios"]]
    text_folios: list[str] = [str(f) for f in (unit.get("text_folios") or folios)]
    folios_csv = ", ".join(folios)
    folio_first = folios[0]
    folio_map_meta = smap_folios or {}

    assembled_blocks: list[str] = []
    referenced_assets: list[str] = []
    fn_defs: dict[str, str] = {}
    prev_was_blocked = False

    lead_pic, lead_fname = _plate_lead_block(unit, lang="de")
    if lead_pic and lead_fname:
        assembled_blocks.append(lead_pic)
        referenced_assets.append(lead_fname)

    for fid in text_folios:
        jdata = _load_folio_json(folios_dir, fid)
        fmeta = folio_map_meta.get(fid, {})
        bhl_label = str(jdata.get("bhl_label") or fmeta.get("bhl_label") or f"Folio {fid}")
        is_blocked = bool(fmeta.get("transcription_blocked") or jdata.get("transcription_blocked"))

        if is_blocked:
            assembled_blocks.append(_render_blocked_folio_notice_de(fid, bhl_label))
            prev_was_blocked = True
            continue

        rst_path = folios_dir / f"{fid}.rst"
        if not rst_path.is_file():
            raise FileNotFoundError(f"Missing folio transcription for {unit_path}: {rst_path}")

        _, raw_body_blocks, raw_fn_blocks = _parse_folio_rst_safe(
            rst_path.read_text(encoding="utf-8")
        )
        for fblk in raw_fn_blocks:
            m_fn = _FOOTNOTE_START_RE.match(fblk.strip())
            if m_fn:
                fn_defs[m_fn.group(1)] = fblk.strip()

        clean_blocks: list[str] = []
        for blk in raw_body_blocks:
            s = blk.strip()
            if not s or _INLINE_FOLIO_RE.match(s):
                continue
            if is_heading_block(s):
                clean_blocks.append(s)
            else:
                clean_blocks.append(_clean_prose_block(blk))

        if clean_blocks:
            can_merge = (
                not prev_was_blocked
                and bool(assembled_blocks)
                and should_merge_folio_boundary(assembled_blocks[-1], clean_blocks[0])
            )
            if can_merge:
                assembled_blocks[-1] = join_across_folio_boundary(
                    assembled_blocks[-1], clean_blocks[0]
                )
                clean_blocks = clean_blocks[1:]
            assembled_blocks.extend(clean_blocks)
        prev_was_blocked = False

    body_joined = "\n\n".join(assembled_blocks).strip()

    ref_order: list[str] = []
    for fn_id in _FN_REF_RE.findall(body_joined):
        if fn_id not in ref_order:
            ref_order.append(fn_id)
    fn_out_blocks = [fn_defs[fn_id] for fn_id in ref_order if fn_id in fn_defs]

    anchor_de = f"kunstformen_der_natur-{unit_path.replace('/', '-')}-de"
    fm_str = _format_frontmatter(
        [
            ("order", str(order)),
            ("layout", "book"),
            ("type", "de"),
            ("language", "de"),
            ("title", title_de),
            ("subtitle", subtitle_de),
            ("breadcrumb_title", breadcrumb_de),
            ("canonical_id", canonical_id),
            ("original_id", canonical_id),
            ("folio", folio_first),
            ("folios", folios_csv),
            ("tracks", UNIT_TRACKS),
        ]
    )

    parts: list[str] = [
        fm_str,
        f".. _{anchor_de}:",
        _rst_overlined_h1(title_de),
        f".. rubric:: {rubric_de}",
    ]
    if body_joined:
        parts.append(body_joined)
    if fn_out_blocks:
        parts.append("----")
        parts.extend(fn_out_blocks)

    return "\n\n".join(p for p in parts if p).rstrip() + "\n", referenced_assets


def _render_unit_provenance(
    folios: list[str],
    folios_dir: Path,
    smap_folios: dict[str, Any],
    *,
    repo_root: Path,
    unit_rel_docsrc: str,
) -> str:
    """Render deterministic compact ``provenance-colophon`` container for ``notes.rst``."""
    records = [
        FolioRecord(
            folio_id=fid,
            rst_path=(folios_dir / f"{fid}.rst") if (folios_dir / f"{fid}.rst").is_file() else None,
            png_path=(folios_dir / f"{fid}.png") if (folios_dir / f"{fid}.png").is_file() else None,
            notes_path=(
                (folios_dir / f"{fid}.notes.rst")
                if (folios_dir / f"{fid}.notes.rst").is_file()
                else None
            ),
            json_path=(
                (folios_dir / f"{fid}.json") if (folios_dir / f"{fid}.json").is_file() else None
            ),
            page=str((smap_folios.get(fid) or {}).get("bhl_label") or f"p. {int(fid)}"),
        )
        for fid in folios
    ]
    return render_provenance_colophon(
        records,
        repo_root=repo_root,
        gh_org=GH_ORG,
        gh_repo=GH_REPO,
        gh_branch=GH_BRANCH,
        unit_rel_docsrc=unit_rel_docsrc,
    )


def audit_kunstformen_structure(
    ed_dir: Path,
    smap: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Audit all rendered BHL scans, transcriptions, true-color plates, and blocked folios."""
    ed_dir = ed_dir.resolve()
    smap_path = ed_dir / "structure_map.json"
    if smap is None:
        smap = json.loads(smap_path.read_text(encoding="utf-8")) if smap_path.is_file() else {}
    folios_dir = ed_dir / "folios"

    disk_scans = sorted(
        p.stem
        for p in folios_dir.glob("[0-9][0-9][0-9][0-9].png")
        if re.fullmatch(r"\d{4}", p.stem)
    )
    disk_scan_set = set(disk_scans)
    raw_folios = smap.get("folios")
    mapped_folios: dict[str, Any] = raw_folios if isinstance(raw_folios, dict) else {}
    mapped_set = set(mapped_folios.keys())

    unmapped_scans = sorted(disk_scan_set - mapped_set)
    missing_scans = sorted(mapped_set - disk_scan_set)

    unit_folios_all: list[str] = [
        str(fid) for u in (smap.get("units") or []) for fid in (u.get("folios") or [])
    ]
    seen_unit: set[str] = set()
    duplicate_folios: list[str] = []
    for fid in unit_folios_all:
        if fid in seen_unit:
            duplicate_folios.append(fid)
        seen_unit.add(fid)

    transcribed = 0
    blocked: list[str] = []
    missing_rst: list[str] = []
    missing_notes: list[str] = []
    missing_plates: list[str] = []
    inverted_flagged: list[str] = []
    total_plates = 0

    for fid in disk_scans:
        entry = mapped_folios.get(fid, {})
        kind = str(entry.get("kind") or "body")
        is_non_content = kind in NON_CONTENT_FOLIO_KINDS
        jdata = _load_folio_json(folios_dir, fid)
        rst_p = folios_dir / f"{fid}.rst"
        notes_p = folios_dir / f"{fid}.notes.rst"

        if not is_non_content and not notes_p.is_file():
            missing_notes.append(fid)

        is_blocked = bool(entry.get("transcription_blocked") or jdata.get("transcription_blocked"))
        if is_blocked:
            blocked.append(fid)
        elif not is_non_content:
            if rst_p.is_file():
                transcribed += 1
            else:
                missing_rst.append(fid)

        for g in jdata.get("graphics") or []:
            total_plates += 1
            gfile = str(g.get("file") or "").strip()
            if not gfile or not (folios_dir / gfile).is_file():
                missing_plates.append(f"{fid}:{gfile}")
            if g.get("invert_png") is True:
                inverted_flagged.append(f"{fid}:{gfile}")

    raw_publish_audit = audit_edition_structure(ed_dir)
    ok = (
        smap_path.is_file()
        and not unmapped_scans
        and not missing_scans
        and not duplicate_folios
        and not missing_rst
        and not missing_notes
        and not missing_plates
        and not inverted_flagged
    )
    return {
        "edition": EDITION_SLUG,
        "total_scans": len(disk_scans),
        "transcribed_folios": transcribed,
        "blocked_folios": blocked,
        "unmapped_scans": unmapped_scans,
        "missing_scans": missing_scans,
        "duplicate_folios": duplicate_folios,
        "missing_rst": missing_rst,
        "missing_notes": missing_notes,
        "total_plates": total_plates,
        "missing_plates": missing_plates,
        "inverted_flagged": inverted_flagged,
        "publish_audit_missing_rst": raw_publish_audit.get("missing_rst", []),
        "ok": ok,
    }


def _sync_container_summaries(
    ed_dir: Path,
    book_docsrc: Path,
    smap: dict[str, Any],
    *,
    write: bool,
    diffs: list[str],
    expected_files: set[str],
) -> list[str]:
    """Compile Book Root and Decade/Supplement container ``summary.rst`` pages."""
    summaries_dir = ed_dir / "summaries"
    written: list[str] = []

    specs: list[tuple[Path, Path, str, str, list[tuple[str, str]]]] = [
        (
            summaries_dir / "index.rst",
            book_docsrc / "summary.rst",
            "kunstformen_der_natur-summary",
            "Summary — Art Forms in Nature",
            [
                ("layout", "book"),
                ("type", "summary"),
                ("title", "Summary — Art Forms in Nature"),
                ("canonical_id", "Kunstformen der Natur (Summary)"),
                ("breadcrumb_title", "Summary"),
                ("folio", "0009"),
                ("folios", "0009"),
                ("tracks", ROOT_TRACKS),
            ],
        ),
    ]

    for col in smap.get("collections") or []:
        cpath = str(col.get("path") or "").strip()
        if not cpath or cpath == ".":
            continue
        src = summaries_dir / cpath / "index.rst"
        if not src.is_file():
            continue
        title_en = str(col.get("title") or cpath).strip()
        order_val = str(col.get("order") or "")
        folio_val = str(col.get("folio") or "0009")
        specs.append(
            (
                src,
                book_docsrc / cpath / "summary.rst",
                f"kunstformen_der_natur-{cpath.replace('/', '-')}-summary",
                f"Summary — {title_en}",
                [
                    ("layout", "book"),
                    ("type", "summary"),
                    ("order", order_val),
                    ("title", f"Summary — {title_en}"),
                    ("canonical_id", f"{title_en} (Summary)"),
                    ("breadcrumb_title", "Summary"),
                    ("folio", folio_val),
                    ("folios", folio_val),
                    ("tracks", PART_TRACKS),
                ],
            )
        )

    for src_path, dst_path, anchor, title, fm_fields in specs:
        if not src_path.is_file():
            continue
        _, body = _split_source_meta_and_body(src_path.read_text(encoding="utf-8"))
        body = _strip_inline_folio_directives(body)
        rendered = (
            f"{_format_frontmatter(fm_fields)}\n\n"
            f".. _{anchor}:\n\n"
            f"{_rst_overlined_h1(title)}\n\n"
            f"{body.rstrip()}\n"
        )
        rel = dst_path.relative_to(book_docsrc).as_posix()
        expected_files.add(rel)
        if _write_if_changed(dst_path, rendered, write=write):
            diffs.append(rel)
            written.append(rel)
    return written


def assemble_edition(
    repo_root: Path | None = None,
    *,
    write: bool = True,
) -> dict[str, Any]:
    """Deterministically compile ``docsrc/kunstformen_der_natur/`` from ``resources/``."""
    repo_root = (repo_root or default_repo_root()).resolve()
    ed_dir = repo_root / "resources" / EDITION_SLUG
    folios_dir = ed_dir / "folios"
    svgs_dir = ed_dir / "svgs"
    en_dir = ed_dir / "en"
    summaries_dir = ed_dir / "summaries"
    notes_dir = ed_dir / "notes"
    apparatus_dir = ed_dir / "apparatus"
    book_docsrc = repo_root / "docsrc" / BOOK_DOCSRC

    smap_path = ed_dir / "structure_map.json"
    if not smap_path.is_file():
        raise FileNotFoundError(f"Missing structure_map.json: {smap_path}")
    smap: dict[str, Any] = json.loads(smap_path.read_text(encoding="utf-8"))
    smap_folios: dict[str, Any] = smap.get("folios") or {}
    units: list[dict[str, Any]] = list(smap.get("units") or [])

    diffs: list[str] = []
    expected_files: set[str] = set()

    # 1. Sync declarative collection container pages
    containers: list[dict[str, Any]] = list(smap.get("collections") or [])
    coll_results = sync_collection_containers(book_docsrc, containers, write=write)
    for cr in coll_results:
        rel_c = str(cr.get("path") or "index.rst")
        expected_files.add(rel_c)
        if cr.get("changed"):
            diffs.append(rel_c)

    # 2. Copy Book Root hero cover & Supplement cover plates
    cover_pairs = (
        ("0009.g1.jpg", "0009.g1.jpg"),
        ("0539.g1.jpg", "supplement/0539.g1.jpg"),
    )
    for root_asset, dst_sub in cover_pairs:
        src_p = folios_dir / root_asset
        if src_p.is_file():
            dst_p = book_docsrc / dst_sub
            expected_files.add(dst_sub)
            if _copy_if_changed(src_p, dst_p, write=write):
                diffs.append(dst_sub)

    # 3. Copy German title page (title-de.rst)
    title_de_src = apparatus_dir / "title-de.rst"
    if title_de_src.is_file():
        dst_tde = book_docsrc / "title-de.rst"
        expected_files.add("title-de.rst")
        if _write_if_changed(dst_tde, title_de_src.read_text(encoding="utf-8"), write=write):
            diffs.append("title-de.rst")

    # 4. Container summaries
    _sync_container_summaries(
        ed_dir,
        book_docsrc,
        smap,
        write=write,
        diffs=diffs,
        expected_files=expected_files,
    )

    # 5. Compile all units across 4 tracks (index.rst, de.rst, summary.rst, notes.rst)
    plates_copied = 0
    svgs_copied = 0
    for unit in units:
        unit_path = str(unit["path"])
        order = int(unit["order"])
        canonical_id = str(unit["canonical_id"])
        title_en = str(unit["title_en"]).strip()
        subtitle_en = str(unit.get("subtitle_en") or "").strip()
        rubric_en = str(
            unit.get("rubric_en") or "Ernst Haeckel — Art Forms in Nature (1899–1904)"
        ).strip()
        title_de = str(unit["title_de"]).strip()
        breadcrumb_en = str(unit.get("breadcrumb_en") or canonical_id).strip()
        folios = [str(f) for f in unit["folios"]]
        folios_csv = ", ".join(folios)
        folio_first = folios[0]
        unit_dir = book_docsrc / unit_path
        anchor_base = f"kunstformen_der_natur-{unit_path.replace('/', '-')}"

        # Track A: German (de.rst) compiled strictly from folios/<NNNN>.rst
        de_rst, referenced_assets = compile_unit_de_rst(unit, folios_dir, smap_folios)
        de_dst = unit_dir / "de.rst"
        de_rel = de_dst.relative_to(book_docsrc).as_posix()
        expected_files.add(de_rel)
        if _write_if_changed(de_dst, de_rst, write=write):
            diffs.append(de_rel)

        # Copy referenced true-color plate assets byte-for-byte
        for asset in referenced_assets:
            src_a = folios_dir / asset
            dst_a = unit_dir / asset
            rel_a = dst_a.relative_to(book_docsrc).as_posix()
            expected_files.add(rel_a)
            plates_copied += 1
            if _copy_if_changed(src_a, dst_a, write=write):
                diffs.append(rel_a)

        # Copy optional calibrated 3D .euclid-graphic companion SVG(s)
        companion_svgs: list[str] = [str(s) for s in (unit.get("companion_svgs") or [])]
        for svg_name in companion_svgs:
            src_s = svgs_dir / svg_name
            dst_s = unit_dir / svg_name
            rel_s = dst_s.relative_to(book_docsrc).as_posix()
            expected_files.add(rel_s)
            svgs_copied += 1
            if _copy_if_changed(src_s, dst_s, write=write):
                diffs.append(rel_s)

        # Track B: English (index.rst)
        en_src = en_dir / f"{unit_path}.rst"
        if not en_src.is_file():
            raise FileNotFoundError(f"Missing English source for {unit_path}: {en_src}")
        _, en_body = _split_source_meta_and_body(en_src.read_text(encoding="utf-8"))
        en_body = _strip_inline_folio_directives(_TOCTREE_SPLIT_RE.split(en_body)[0].strip())

        en_lead_pic, en_lead_fname = _plate_lead_block(unit, lang="en")
        excerpt = str(unit.get("excerpt") or "").strip()
        en_fm_fields = [
            ("order", str(order)),
            ("layout", "book"),
            ("type", "en"),
            ("language", "en"),
            ("title", title_en),
            ("subtitle", subtitle_en),
            ("breadcrumb_title", breadcrumb_en),
            ("canonical_id", canonical_id),
            ("original_id", canonical_id),
            ("excerpt", excerpt),
            ("folio", folio_first),
            ("folios", folios_csv),
            ("tracks", UNIT_TRACKS),
        ]
        if en_lead_fname:
            en_fm_fields.append(("card_image", en_lead_fname))
            en_fm_fields.append(("media_style", "plate"))
        en_fm = _format_frontmatter(en_fm_fields)
        en_parts = [
            en_fm,
            f".. _{anchor_base}:",
            _rst_overlined_h1(title_en),
            f".. rubric:: {rubric_en}",
        ]
        if en_lead_pic:
            en_parts.append(en_lead_pic)
        en_parts.append(en_body)
        en_parts.append(
            ".. toctree::\n   :hidden:\n\n   de\n   summary\n   notes"
        )
        en_rst = "\n\n".join(p for p in en_parts if p).rstrip() + "\n"
        en_dst = unit_dir / "index.rst"
        en_rel = en_dst.relative_to(book_docsrc).as_posix()
        expected_files.add(en_rel)
        if _write_if_changed(en_dst, en_rst, write=write):
            diffs.append(en_rel)

        # Track C: Summary (summary.rst)
        sum_src = summaries_dir / f"{unit_path}.rst"
        if not sum_src.is_file():
            raise FileNotFoundError(f"Missing summary source for {unit_path}: {sum_src}")
        _, sum_body = _split_source_meta_and_body(sum_src.read_text(encoding="utf-8"))
        sum_body = _strip_inline_folio_directives(sum_body)
        sum_title = f"Summary — {title_en}"
        sum_fm = _format_frontmatter(
            [
                ("order", str(order)),
                ("layout", "book"),
                ("type", "summary"),
                ("title", sum_title),
                ("breadcrumb_title", "Summary"),
                ("canonical_id", f"{canonical_id} (Summary)"),
                ("folio", folio_first),
                ("folios", folios_csv),
                ("tracks", UNIT_TRACKS),
            ]
        )
        sum_rst = (
            f"{sum_fm}\n\n"
            f".. _{anchor_base}-summary:\n\n"
            f"{_rst_overlined_h1(sum_title)}\n\n"
            f"{sum_body.rstrip()}\n"
        )
        sum_dst = unit_dir / "summary.rst"
        sum_rel = sum_dst.relative_to(book_docsrc).as_posix()
        expected_files.add(sum_rel)
        if _write_if_changed(sum_dst, sum_rst, write=write):
            diffs.append(sum_rel)

        # Track D: Notes (notes.rst) + companion SVG(s) + compact provenance-colophon
        notes_src = notes_dir / f"{unit_path}.rst"
        if not notes_src.is_file():
            raise FileNotFoundError(f"Missing notes source for {unit_path}: {notes_src}")
        _, notes_body = _split_source_meta_and_body(notes_src.read_text(encoding="utf-8"))
        notes_body = _strip_inline_folio_directives(
            _PROVENANCE_SPLIT_RE.split(notes_body)[0].strip()
        )
        unit_rel_docsrc = f"{BOOK_DOCSRC}/{unit_path}"
        colophon = _render_unit_provenance(
            folios,
            folios_dir,
            smap_folios,
            repo_root=repo_root,
            unit_rel_docsrc=unit_rel_docsrc,
        )
        notes_title = f"Notes — {title_en}"
        notes_fm = _format_frontmatter(
            [
                ("order", str(order)),
                ("layout", "book"),
                ("type", "notes"),
                ("title", notes_title),
                ("breadcrumb_title", "Notes"),
                ("canonical_id", f"{canonical_id} (Notes)"),
                ("folio", folio_first),
                ("folios", folios_csv),
                ("tracks", UNIT_TRACKS),
            ]
        )
        notes_parts = [
            notes_fm,
            f".. _{anchor_base}-notes:",
            _rst_overlined_h1(notes_title),
            notes_body,
        ]
        for svg_name in companion_svgs:
            if svg_name not in notes_body:
                notes_parts.append(
                    f".. figure:: {svg_name}\n"
                    f"   :class: euclid-graphic\n"
                    f"   :alt: Exact symbolic 3D polyhedral model for {title_en}\n\n"
                    f"   Exact symbolic polyhedral reconstruction for {title_de}."
                )
        notes_parts.append(colophon)
        notes_rst = "\n\n".join(p for p in notes_parts if p).rstrip() + "\n"
        notes_dst = unit_dir / "notes.rst"
        notes_rel = notes_dst.relative_to(book_docsrc).as_posix()
        expected_files.add(notes_rel)
        if _write_if_changed(notes_dst, notes_rst, write=write):
            diffs.append(notes_rel)

    # 6. Prune stale files inside book_docsrc not emitted by this deterministic compile
    pruned: list[str] = []
    if book_docsrc.is_dir():
        for existing in sorted(book_docsrc.rglob("*")):
            if not existing.is_file():
                continue
            rel = existing.relative_to(book_docsrc).as_posix()
            if rel not in expected_files:
                pruned.append(rel)
                diffs.append(f"PRUNE:{rel}")
                if write:
                    existing.unlink()

    audit = audit_kunstformen_structure(ed_dir, smap=smap)
    return {
        "edition": EDITION_SLUG,
        "units": len(units),
        "plates_copied": plates_copied,
        "svgs_copied": svgs_copied,
        "expected_files": len(expected_files),
        "diffs": diffs,
        "pruned": pruned,
        "audit": audit,
        "ok": (not diffs) if not write else True,
    }


def assemble_all(
    repo_root: Path | None = None,
    *,
    write: bool = True,
) -> dict[str, Any]:
    """Assemble all editions in ``geometor/haeckel`` (entrypoint for ``publish assemble``)."""
    res = assemble_edition(repo_root=repo_root, write=write)
    return {
        "repo": GH_REPO,
        "editions": [res],
        "diffs": res["diffs"],
        "ok": res["ok"],
    }


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint supporting ``--check``, ``--json``, and ``--repo``."""
    parser = argparse.ArgumentParser(description="Assemble geometor/haeckel Book Codex.")
    parser.add_argument("--repo", type=Path, default=None, help="Repository root path.")
    parser.add_argument("--check", action="store_true", help="Dry-run drift check.")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON summary.")
    args = parser.parse_args(argv)
    result = assemble_all(repo_root=args.repo, write=not args.check)
    if args.as_json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        ed = result["editions"][0]
        print(
            f"[{EDITION_SLUG}] units={ed['units']} plates={ed['plates_copied']} "
            f"svgs={ed['svgs_copied']} diffs={len(result['diffs'])} "
            f"audit_ok={ed['audit']['ok']}"
        )
    return 0 if (not args.check or not result["diffs"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
