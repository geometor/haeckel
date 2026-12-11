"""Unit and symbolic verification tests for ``geometor.haeckel``."""

from __future__ import annotations

from pathlib import Path

import pytest
import sympy as sp

from geometor.haeckel import __version__, run
from geometor.haeckel.figures import PLATE_SVG_SPECS, generate_companion_svgs
from geometor.haeckel.promorphology import (
    generate_point_group,
    get_promorphology_catalog,
    get_promorphology_class,
    verify_orthogonal_generators,
)
from geometor.haeckel.radiolaria import (
    build_callimitra_model,
    build_radiolarian_solid,
    get_radiolarian_catalog,
    get_radiolarian_specimen,
    prove_crystallographic_restriction,
    prove_euler_goldberg_obstruction,
    prove_plateau_tetrahedral_angle,
    render_radiolarian_svg,
)


def test_version_and_cli() -> None:
    """Verify semantic version and clean zero-argument CLI execution."""
    assert __version__ == "0.1.1"
    assert run([]) == 0


def test_cli_help_exits_cleanly() -> None:
    """Verify ``--help`` exits cleanly with code ``0``."""
    with pytest.raises(SystemExit) as exc_info:
        run(["--help"])
    assert exc_info.value.code == 0


def test_radiolarian_catalog_invariants() -> None:
    """Verify all five canonical polyhedral Radiolaria satisfy exact Euler and spread laws."""
    catalog = get_radiolarian_catalog()
    assert len(catalog) == 5

    by_key = {s.key: s for s in catalog}
    assert by_key["circogonia_icosahedra"].kunstformen_plate == 1
    assert by_key["circogonia_icosahedra"].dihedral_spread == sp.Rational(4, 9)
    assert by_key["circorrhegma_dodecahedra"].dihedral_spread == sp.Rational(4, 5)
    assert by_key["circoporus_octahedrus"].dihedral_spread == sp.Rational(8, 9)
    assert by_key["callimitra_carolotae"].dihedral_spread == sp.Rational(8, 9)
    assert by_key["hexacontium_asteracanthion"].dihedral_spread == sp.Integer(1)

    for spec in catalog:
        assert spec.euler_characteristic == 2
        assert not spec.dihedral_spread.has(sp.Float)
        assert not spec.edge_quadrance.has(sp.Float)
        assert get_radiolarian_specimen(spec.key) == spec


def test_radiolarian_solids_and_svgs(tmp_path: Path) -> None:
    """Verify vacuated Solid3D construction and calibrated ``.euclid-graphic`` SVG emission."""
    callimitra = build_callimitra_model()
    assert callimitra.num_vertices > 4
    ico = build_radiolarian_solid("circogonia_icosahedra", hollow=True)
    assert ico.num_vertices > 12

    svg = render_radiolarian_svg("circogonia_icosahedra")
    assert "geometor-svg euclid-graphic" in svg
    assert 'data-coord-space="math"' in svg
    for layer in ("graphics", "highlights", "elements", "points", "labels"):
        assert f'data-layer="{layer}"' in svg
    assert "--geom-fg" in svg
    assert 'id="geom-tick-1"' in svg
    assert "<script" not in svg.lower()

    written = generate_companion_svgs(tmp_path)
    assert len(written) == len(PLATE_SVG_SPECS)
    for path in written:
        text = path.read_text(encoding="utf-8")
        assert "geometor-svg euclid-graphic" in text
        assert "--geom-fg" in text
        assert "<script" not in text.lower()


def test_exact_morphological_theorems() -> None:
    """Verify exact symbolic proofs of Euler–Goldberg, crystallographic restriction, and Plateau."""
    eg = prove_euler_goldberg_obstruction()
    assert eg.proved is True
    assert eg.pure_hexagonal_rhs == 0
    assert eg.minimum_pentagons_for_hex_pent_cage == 12

    cr = prove_crystallographic_restriction()
    assert cr.proved is True
    assert cr.allowed_orders == (1, 2, 3, 4, 6)
    assert cr.fivefold_is_integer is False

    pt = prove_plateau_tetrahedral_angle()
    assert pt.proved is True
    assert pt.cos_maraldi == sp.Rational(-1, 3)
    assert pt.maraldi_spread == sp.Rational(8, 9)


def test_promorphology_schoenflies_groups() -> None:
    """Verify every Promorphology symmetry class has exact orthogonal generators and group order."""
    catalog = get_promorphology_catalog()
    assert len(catalog) == 10
    for cls in catalog:
        assert verify_orthogonal_generators(cls.generators) is True
        elements = generate_point_group(cls.generators)
        assert len(elements) == cls.group_order
        assert get_promorphology_class(cls.key) == cls


def test_codex_assembly_zero_drift() -> None:
    """Verify deterministic codex assembly has zero drift and passes full folio audit."""
    from geometor.haeckel.assemble import assemble_edition

    repo_root = Path(__file__).resolve().parents[1]
    res = assemble_edition(repo_root=repo_root, write=False)
    assert res["units"] == 109
    assert res["plates_copied"] == 100
    assert res["svgs_copied"] == 5
    assert res["diffs"] == []
    assert res["audit"]["ok"] is True

