r"""Exact symbolic Promorphology and Schoenflies point-group generators.

Formalizes Ernst Haeckel's **1866 *Promorphologie*** (*Generelle Morphologie
der Organismen*, Band I, Viertes Buch, pp. 375–574) and the stereometric
classification in ***Kunstformen der Natur* Supplement-Heft (1904), Table 2
(p. 49)**: *Übersicht über die Hauptgruppen der geometrischen Grundformen*.

Every Schoenflies point group is represented by exact symbolic :math:`3 \\times 3`
orthogonal matrices over :math:`\\mathbb{Q}`, :math:`\\mathbb{Q}(\\sqrt{2})`,
:math:`\\mathbb{Q}(\\sqrt{3})`, or :math:`\\mathbb{Q}(\\phi)`—zero floating-point
approximations.
"""

from __future__ import annotations

from dataclasses import dataclass

import sympy as sp
from geometor.polyhedra import PHI, PHI_INV

__all__ = [
    "PromorphologyClass",
    "generate_point_group",
    "get_promorphology_catalog",
    "get_promorphology_class",
    "reflection_matrix_x",
    "reflection_matrix_z",
    "rotation_matrix_z",
    "verify_orthogonal_generators",
]


@dataclass(frozen=True)
class PromorphologyClass:
    """Exact mapping between a Haeckelian *Grundform* and its Schoenflies group."""

    key: str
    haeckel_german: str
    haeckel_latin: str
    english_name: str
    schoenflies: str
    group_order: int | None
    field_name: str
    kunstformen_plates: tuple[int, ...]
    representative_taxa: tuple[str, ...]
    generators: tuple[sp.Matrix, ...]
    notes: str


def rotation_matrix_z(n: int) -> sp.Matrix:
    r"""Return the exact :math:`3 \\times 3` rotation by :math:`2\\pi/n` about the z-axis.

    Args:
        n: Positive integer rotational order (:math:`n \\ge 1`).

    Returns:
        Exact symbolic orthogonal matrix in :math:`SO(3)`.
    """
    if n < 1:
        raise ValueError(f"Rotation order must be positive, got {n}")
    theta = 2 * sp.pi / sp.Integer(n)
    c = sp.simplify(sp.cos(theta))
    s = sp.simplify(sp.sin(theta))
    return sp.Matrix([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def reflection_matrix_x() -> sp.Matrix:
    r"""Return the exact mirror reflection across the yz-plane (:math:`x \\mapsto -x`)."""
    return sp.Matrix([[-1, 0, 0], [0, 1, 0], [0, 0, 1]])


def reflection_matrix_z() -> sp.Matrix:
    r"""Return the exact mirror reflection across the xy-plane (:math:`z \mapsto -z`)."""
    return sp.Matrix([[1, 0, 0], [0, 1, 0], [0, 0, -1]])


def _inversion_matrix() -> sp.Matrix:
    """Return central spatial inversion :math:`-I_3`."""
    return sp.Matrix([[-1, 0, 0], [0, -1, 0], [0, 0, -1]])


def _rot_x_half() -> sp.Matrix:
    """Return 180-degree rotation about the x-axis."""
    return sp.Matrix([[1, 0, 0], [0, -1, 0], [0, 0, -1]])


def _cyclic_xyz() -> sp.Matrix:
    r"""Return cyclic 3-fold rotation :math:`(x, y, z) \\mapsto (y, z, x)`."""
    return sp.Matrix([[0, 1, 0], [0, 0, 1], [1, 0, 0]])


def _swap_xy_reflection() -> sp.Matrix:
    r"""Return diagonal mirror reflection :math:`(x, y, z) \\mapsto (y, x, z)`."""
    return sp.Matrix([[0, 1, 0], [1, 0, 0], [0, 0, 1]])


def _icosahedral_fivefold() -> sp.Matrix:
    r"""Return an exact 5-fold rotation generator of :math:`I_h` over :math:`\\mathbb{Q}(\\phi)`.

    Uses the classical golden-field orthogonal matrix of order 5 fixing the
    icosahedral vertex axis :math:`(0, 1, \\phi)`:

    .. math::

       R_5 = \\frac{1}{2} \\begin{pmatrix}
         -\\phi^{-1} & -\\phi & 1 \\\\
          \\phi      & -1     & -\\phi^{-1} \\\\
          1          & \\phi^{-1} & \\phi
       \\end{pmatrix}.
    """
    half = sp.Rational(1, 2)
    return sp.Matrix(
        [
            [sp.simplify(-half * PHI_INV), sp.simplify(-half * PHI), half],
            [sp.simplify(half * PHI), -half, sp.simplify(-half * PHI_INV)],
            [half, sp.simplify(half * PHI_INV), sp.simplify(half * PHI)],
        ]
    )


def _canonical_expr(expr: sp.Expr) -> sp.Expr:
    r"""Fast exact canonicalization for entries in :math:`\\mathbb{Q}(\\sqrt{d})`."""
    expanded = sp.expand(expr)
    if expanded.is_Rational:
        return expanded
    if not expanded.has(sp.sin, sp.cos, sp.tan):
        has_nested = any(
            isinstance(p, sp.Pow) and not p.base.is_Rational for p in expanded.atoms(sp.Pow)
        )
        if not has_nested:
            return expanded
    return sp.radsimp(expanded)


def _matrix_bucket(m: sp.Matrix) -> tuple[int, ...]:
    """Hash bucket index for O(1) lookup (equality is ALWAYS verified symbolically)."""
    return tuple(round(float(sp.N(x, 15)) * 10**9) for x in m)


def _matrices_symbolically_equal(a: sp.Matrix, b: sp.Matrix) -> bool:
    """Return True iff every entry of ``a - b`` simplifies identically to 0."""
    for x, y in zip(a, b, strict=True):
        diff = sp.expand(x - y)
        if diff == 0:
            continue
        if sp.simplify(diff) != 0:
            return False
    return True


def generate_point_group(
    generators: tuple[sp.Matrix, ...],
    *,
    max_order: int = 200,
) -> list[sp.Matrix]:
    r"""Enumerate the exact finite matrix group generated by ``generators``.

    Uses O(1) hash bucketing paired with 100% exact symbolic zero-testing
    (``sp.expand`` / ``sp.simplify``) so nested cyclotomic radicals (such as
    :math:`C_{5v}`) close cleanly without duplicate representations.

    Args:
        generators: Tuple of :math:`3 \\times 3` exact orthogonal matrices.
        max_order: Safety cap preventing unbounded loops on infinite groups.

    Returns:
        List of all distinct group elements as exact ``sp.Matrix`` objects.

    Raises:
        RuntimeError: If the generated group exceeds ``max_order``.
    """
    ident = sp.eye(3)
    buckets: dict[tuple[int, ...], list[sp.Matrix]] = {_matrix_bucket(ident): [ident]}
    elements: list[sp.Matrix] = [ident]
    queue: list[sp.Matrix] = [ident]

    while queue:
        cur = queue.pop(0)
        for gen in generators:
            prod = sp.Matrix(cur * gen).applyfunc(_canonical_expr)
            bkey = _matrix_bucket(prod)
            candidates = buckets.get(bkey, [])
            if any(_matrices_symbolically_equal(prod, existing) for existing in candidates):
                continue
            buckets.setdefault(bkey, []).append(prod)
            elements.append(prod)
            if len(elements) > max_order:
                raise RuntimeError(f"Generated group exceeded max_order={max_order}")
            queue.append(prod)

    return elements


def verify_orthogonal_generators(generators: tuple[sp.Matrix, ...]) -> bool:
    r"""Verify every generator satisfies :math:`M^T M = I_3` and :math:`\det(M) \in \{\pm 1\}`."""
    ident = sp.eye(3)
    for m in generators:
        mtm = sp.Matrix(m.T * m).applyfunc(lambda e: sp.expand(sp.simplify(e)))
        if mtm != ident:
            return False
        det = sp.simplify(m.det())
        if det not in (sp.Integer(1), sp.Integer(-1)):
            return False
    return True


def _build_catalog() -> tuple[PromorphologyClass, ...]:
    """Construct the canonical Haeckelian Promorphology ↔ Schoenflies catalog."""
    r2x = _rot_x_half()
    c3 = _cyclic_xyz()
    s_xy = _swap_xy_reflection()
    s_x = reflection_matrix_x()
    s_z = reflection_matrix_z()
    inv = _inversion_matrix()
    r5_ih = _icosahedral_fivefold()

    return (
        PromorphologyClass(
            key="anaxonia",
            haeckel_german="Anaxonia (Achsenlose Grundformen)",
            haeckel_latin="Anaxonia / Asymmetria",
            english_name="Anaxonia (Asymmetric Forms)",
            schoenflies="C_1",
            group_order=1,
            field_name="Q",
            kunstformen_plates=(2, 3, 5, 13),
            representative_taxa=("Thalamophora", "Calcispongiae", "Flagellata"),
            generators=(sp.eye(3),),
            notes="Trivial symmetry group C_1; no non-trivial rotational or mirror axes.",
        ),
        PromorphologyClass(
            key="centropolyeder_td",
            haeckel_german="Centropolyeder — Tetraedrische Grundformen",
            haeckel_latin="Centropolyedra (Tetraedra)",
            english_name="Tetrahedral Centropolyhedra",
            schoenflies="T_d",
            group_order=24,
            field_name="Q",
            kunstformen_plates=(31, 61),
            representative_taxa=("Callimitra carolotae", "Cyrtoidea"),
            generators=(c3, r2x, s_xy),
            notes="Full tetrahedral symmetry group T_d of order 24 over Q.",
        ),
        PromorphologyClass(
            key="centropolyeder_oh",
            haeckel_german="Centropolyeder — Oktaedrische und Kubische Grundformen",
            haeckel_latin="Centropolyedra (Octaedra / Hexaedra)",
            english_name="Octahedral and Cubic Centropolyhedra",
            schoenflies="O_h",
            group_order=48,
            field_name="Q",
            kunstformen_plates=(1, 41, 61, 91),
            representative_taxa=("Circoporus octahedrus", "Hexacontium asteracanthion"),
            generators=(rotation_matrix_z(4), c3, inv),
            notes="Full octahedral/cubic symmetry group O_h of order 48 over Q.",
        ),
        PromorphologyClass(
            key="centropolyeder_ih",
            haeckel_german="Centropolyeder — Ikosaedrische und Dodekaedrische Grundformen",
            haeckel_latin="Centropolyedra (Icosaedra / Dodecaedra)",
            english_name="Icosahedral and Dodecahedral Centropolyhedra",
            schoenflies="I_h",
            group_order=120,
            field_name="Q(phi)",
            kunstformen_plates=(1, 11, 61),
            representative_taxa=("Circogonia icosahedra", "Circorrhegma dodecahedra"),
            generators=(r5_ih, c3, inv),
            notes=(
                "Full icosahedral group I_h of order 120 over Q(phi); non-crystallographic "
                "5-fold axes realized in floating siliceous Phaeodaria."
            ),
        ),
        PromorphologyClass(
            key="stauraxonia_c4v",
            haeckel_german="Stauraxonia — Tetramere Pyramiden (Vierstrahlige)",
            haeckel_latin="Stauraxonia tetramera",
            english_name="Tetramerous Radial Pyramids",
            schoenflies="C_4v",
            group_order=8,
            field_name="Q",
            kunstformen_plates=(8, 18, 28, 38, 48, 88, 98),
            representative_taxa=("Discomedusae", "Narcomedusae", "Trachomedusae", "Cubomedusae"),
            generators=(rotation_matrix_z(4), s_x),
            notes="Fourfold polar-heteropolar symmetry typical of Scyphozoa and Medusae.",
        ),
        PromorphologyClass(
            key="stauraxonia_c5v",
            haeckel_german="Stauraxonia — Pentamere Pyramiden (Fünfstrahlige)",
            haeckel_latin="Stauraxonia pentamera",
            english_name="Pentamerous Radial Pyramids",
            schoenflies="C_5v",
            group_order=10,
            field_name="Q(phi, sqrt(phi+2))",
            kunstformen_plates=(10, 20, 30, 40, 60, 70, 95),
            representative_taxa=("Asteroidea", "Ophiodea", "Crinoidea", "Echinoidea"),
            generators=(rotation_matrix_z(5), s_x),
            notes="Fivefold echinoderm and pentamerous botanical symmetry group C_5v.",
        ),
        PromorphologyClass(
            key="stauraxonia_d6h",
            haeckel_german="Stauraxonia — Hexamere Doppelpyramiden (Sechsstrahlige)",
            haeckel_latin="Stauraxonia hexamera homopola",
            english_name="Hexamerous Homopolar Bipyramids",
            schoenflies="D_6h",
            group_order=24,
            field_name="Q(sqrt(3))",
            kunstformen_plates=(4, 9, 19, 39, 49, 69, 84),
            representative_taxa=("Diatomea", "Hexacoralla", "Spumellaria"),
            generators=(rotation_matrix_z(6), s_x, s_z),
            notes="Sixfold homopolar prismatic/bipyramidal symmetry shared by diatoms and corals.",
        ),
        PromorphologyClass(
            key="stauraxonia_c8v",
            haeckel_german="Stauraxonia — Oktomere Pyramiden (Achtstrahlige)",
            haeckel_latin="Stauraxonia octomera",
            english_name="Octamerous Radial Pyramids",
            schoenflies="C_8v",
            group_order=16,
            field_name="Q(sqrt(2))",
            kunstformen_plates=(8, 17, 27, 48, 88),
            representative_taxa=("Discomedusae", "Octocoralla", "Siphonophorae"),
            generators=(rotation_matrix_z(8), s_x),
            notes="Eightfold radial umbrella symmetry prominent in Haeckel's medusae plates.",
        ),
        PromorphologyClass(
            key="amphithecta",
            haeckel_german="Amphithecta (Zweistrahlig-Symmetrische / Biradiale)",
            haeckel_latin="Amphithecta / Biradialia",
            english_name="Amphithecta (Biradial Forms)",
            schoenflies="D_2h",
            group_order=8,
            field_name="Q",
            kunstformen_plates=(27, 49, 84),
            representative_taxa=("Ctenophora", "Actiniaria", "Pennales Diatomea"),
            generators=(rotation_matrix_z(2), s_x, s_z),
            notes="Two mutually perpendicular sagittal/transverse mirror planes (biradial D_2h).",
        ),
        PromorphologyClass(
            key="eudipleura",
            haeckel_german="Zygopleura / Eudipleura (Zweiseitig-Symmetrische)",
            haeckel_latin="Eudipleura / Bilateralia",
            english_name="Eudipleura (Bilateral Symmetry)",
            schoenflies="C_s",
            group_order=2,
            field_name="Q",
            kunstformen_plates=(44, 54, 67, 74, 87, 94, 99, 100),
            representative_taxa=("Cephalopoda", "Orchideae", "Trochilidae", "Antilopina"),
            generators=(s_x,),
            notes=(
                "Single sagittal reflection plane C_s unifying higher animals and "
                "zygomorphic flora."
            ),
        ),
    )


_PROMORPHOLOGY_CATALOG: tuple[PromorphologyClass, ...] = _build_catalog()


def get_promorphology_catalog() -> tuple[PromorphologyClass, ...]:
    """Return all canonical Haeckelian Promorphology symmetry classes."""
    return _PROMORPHOLOGY_CATALOG


def get_promorphology_class(key: str) -> PromorphologyClass:
    """Return a single ``PromorphologyClass`` by key.

    Args:
        key: Class key (e.g. ``"centropolyeder_ih"``).

    Returns:
        Exact ``PromorphologyClass`` instance.

    Raises:
        KeyError: If ``key`` is unknown.
    """
    for item in _PROMORPHOLOGY_CATALOG:
        if item.key == key:
            return item
    raise KeyError(f"Unknown promorphology class key: {key!r}")
