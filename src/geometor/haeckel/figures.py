"""Exact symbolic SVG companion figure generator for ``geometor.haeckel``.

Generates calibrated theme-adaptive ``.euclid-graphic`` SVGs (using
``geometor.polyhedra.render_solid_svg``) paired analytically with Ernst
Haeckel's core geometric plates in *Kunstformen der Natur* (1899–1904) and
*Supplement-Heft* (1904).
"""

from __future__ import annotations

from pathlib import Path

from geometor.haeckel.radiolaria import (
    get_radiolarian_catalog,
    render_radiolarian_svg,
)

__all__ = [
    "PLATE_SVG_SPECS",
    "generate_companion_svgs",
]

# Mapping from catalog specimen key -> (filename, yaw_deg, pitch_deg, caption)
PLATE_SVG_SPECS: dict[str, tuple[str, float, float, str]] = {
    "circogonia_icosahedra": (
        "haeckel_circogonia_icosahedra.svg",
        31.0,
        21.0,
        "Exact symbolic Q(phi) hollow icosahedron (I_h, spread s = 4/9) modeling "
        "Circogonia icosahedra (Tafel 1, Fig. 1).",
    ),
    "callimitra_carolotae": (
        "haeckel_callimitra_carolotae.svg",
        38.0,
        24.0,
        "Exact symbolic Q hollow tetrahedron (T_d, Maraldi-Plateau spread s = 8/9) "
        "modeling Callimitra carolotae (Tafel 31).",
    ),
    "circoporus_octahedrus": (
        "haeckel_circoporus_octahedrus.svg",
        28.0,
        22.0,
        "Exact symbolic Q hollow octahedron (O_h, spread s = 8/9) modeling "
        "Circoporus octahedrus (Challenger Pl. 117 / Phaeodaria).",
    ),
    "circorrhegma_dodecahedra": (
        "haeckel_circorrhegma_dodecahedra.svg",
        34.0,
        20.0,
        "Exact symbolic Q(phi) hollow dodecahedron (I_h, spread s = 4/5) modeling "
        "Circorrhegma dodecahedra (dual of Circogonia).",
    ),
    "hexacontium_asteracanthion": (
        "haeckel_hexacontium_asteracanthion.svg",
        35.0,
        25.0,
        "Exact symbolic Q hollow hexahedral/triaxial frame (O_h, spread s = 1) "
        "modeling Cubosphaerida / Spumellaria (Tafel 91).",
    ),
}


def generate_companion_svgs(output_dir: Path) -> list[Path]:
    """Write all calibrated companion ``.euclid-graphic`` SVGs into ``output_dir``.

    Args:
        output_dir: Destination directory for generated ``.svg`` files.

    Returns:
        Sorted list of written SVG paths.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    valid_keys = {s.key for s in get_radiolarian_catalog()}
    for key, (fname, yaw, pitch, _caption) in PLATE_SVG_SPECS.items():
        if key not in valid_keys:
            raise KeyError(f"Specimen key {key!r} missing from radiolarian catalog")
        svg_text = render_radiolarian_svg(
            key,
            hollow=True,
            yaw_deg=yaw,
            pitch_deg=pitch,
            style="elemental",
            graphic_id=f"haeckel-{key.replace('_', '-')}",
        )
        dst = output_dir / fname
        dst.write_text(svg_text, encoding="utf-8")
        written.append(dst)
    return sorted(written)
