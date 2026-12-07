r"""Exact symbolic polyhedral Radiolaria and stereometric theorems for Ernst Haeckel.

Constructs 100% exact symbolic ``Solid3D`` models (over :math:`\\mathbb{Q}` and
:math:`\\mathbb{Q}(\\phi)`) of Ernst Haeckel's iconic polyhedral Radiolaria from
*Report on the Radiolaria Collected by H.M.S. Challenger* (1887, Plate 117) and
*Kunstformen der Natur* (1899–1904, Plates 1, 11, 21, 31, 41, 51, 61, 71, 81, 91),
together with exact symbolic proofs of:

- **Euler–Goldberg spherical obstruction** (*Aulonia hexagona*, Taf. 1 / Ch. IX
  of D'Arcy Thompson's *On Growth and Form*): proving :math:`\\sum_k (6-k)F_k = 12`
  so a purely hexagonal closed spherical mesh is topologically impossible.
- **Crystallographic restriction theorem**: proving why 5-fold and icosahedral
  (:math:`I_h`) symmetries cannot tile a periodic 3D Bravais crystal lattice yet
  appear freely in floating siliceous radiolarian skeletons (*Circogonia icosahedra*,
  *Circorrhegma dodecahedra*).
- **Plateau–Maraldi tetrahedral angle** (*Callimitra carolotae*, Taf. 31): exact
  central-vertex cosine :math:`-1/3` and Rational Trigonometry spread :math:`8/9`.
"""

from __future__ import annotations

from dataclasses import dataclass

import sympy as sp
from geometor.polyhedra import (
    PHI,
    Solid3D,
    build_catalog_solid,
    dihedral_spread_3d,
    face_normal_3d,
    get_platonic_solid,
    quadrance_3d,
    render_solid_svg,
    vacuate,
)

__all__ = [
    "CrystallographicRestrictionProof",
    "EulerGoldbergProof",
    "PlateauTetrahedralProof",
    "RadiolarianSpecimen",
    "build_callimitra_model",
    "build_radiolarian_solid",
    "get_radiolarian_catalog",
    "get_radiolarian_specimen",
    "prove_crystallographic_restriction",
    "prove_euler_goldberg_obstruction",
    "prove_plateau_tetrahedral_angle",
    "render_radiolarian_svg",
]


@dataclass(frozen=True)
class RadiolarianSpecimen:
    """Exact symbolic specification of a polyhedral radiolarian skeleton."""

    key: str
    species: str
    order_taxon: str
    polyhedron_key: str
    schoenflies: str
    group_order: int
    kunstformen_plate: int
    challenger_plate: str
    field_name: str
    vertices: int
    edges: int
    faces: int
    euler_characteristic: int
    dihedral_spread: sp.Expr
    edge_quadrance: sp.Expr
    circumradius_quadrance: sp.Expr
    inradius_quadrance: sp.Expr
    notes: str


@dataclass(frozen=True)
class EulerGoldbergProof:
    """Exact symbolic verification of the Euler–Goldberg spherical obstruction."""

    euler_formula: sp.Expr
    face_defect_sum: sp.Expr
    pure_hexagonal_rhs: sp.Expr
    minimum_pentagons_for_hex_pent_cage: int
    goldberg_examples: tuple[tuple[int, int, int, int, int], ...]
    proved: bool


@dataclass(frozen=True)
class CrystallographicRestrictionProof:
    """Exact symbolic proof of the 3D crystallographic restriction theorem."""

    allowed_orders: tuple[int, ...]
    forbidden_sample_orders: tuple[int, ...]
    traces_by_order: dict[int, sp.Expr]
    fivefold_trace: sp.Expr
    fivefold_is_integer: bool
    proved: bool


@dataclass(frozen=True)
class PlateauTetrahedralProof:
    """Exact symbolic verification of *Callimitra carolotae* Plateau-frame geometry."""

    center_to_vertex_dot: sp.Expr
    vertex_quadrance: sp.Expr
    cos_maraldi: sp.Expr
    maraldi_spread: sp.Expr
    dihedral_spread: sp.Expr
    proved: bool


_SPECIMEN_SPECS: tuple[dict[str, object], ...] = (
    {
        "key": "callimitra_carolotae",
        "species": "Callimitra carolotae",
        "order_taxon": "Nassellaria (Stephoidae / Callimitrida)",
        "polyhedron_key": "tetrahedron",
        "schoenflies": "T_d",
        "group_order": 24,
        "kunstformen_plate": 31,
        "challenger_plate": "Plate 63, Fig. 1",
        "field_name": "Q",
        "notes": (
            "Siliceous tetrahedral Plateau soap-film frame: six planar lattice wings "
            "meet four central spines along the exact Maraldi-Plateau angle "
            "(cos theta = -1/3, spread s = 8/9)."
        ),
    },
    {
        "key": "circoporus_octahedrus",
        "species": "Circoporus octahedrus",
        "order_taxon": "Phaeodaria (Circoporidae)",
        "polyhedron_key": "octahedron",
        "schoenflies": "O_h",
        "group_order": 48,
        "kunstformen_plate": 61,
        "challenger_plate": "Plate 117, Fig. 2",
        "field_name": "Q",
        "notes": (
            "Hollow regular octahedral test bearing six orthogonal tubular spines "
            "along the three Cartesian axes; octahedral dihedral spread s = 8/9."
        ),
    },
    {
        "key": "circogonia_icosahedra",
        "species": "Circogonia icosahedra",
        "order_taxon": "Phaeodaria (Circoporidae)",
        "polyhedron_key": "icosahedron",
        "schoenflies": "I_h",
        "group_order": 120,
        "kunstformen_plate": 1,
        "challenger_plate": "Plate 117, Fig. 1",
        "field_name": "Q(phi)",
        "notes": (
            "Hollow regular icosahedral radiolarian skeleton (Tafel 1, Fig. 1) with "
            "twenty equilateral triangular faces and twelve radial spines over Q(phi); "
            "dihedral spread s = 4/9. Realizes non-crystallographic I_h symmetry "
            "forbidden to periodic Bravais crystals."
        ),
    },
    {
        "key": "circorrhegma_dodecahedra",
        "species": "Circorrhegma dodecahedra",
        "order_taxon": "Phaeodaria (Circoporidae)",
        "polyhedron_key": "dodecahedron",
        "schoenflies": "I_h",
        "group_order": 120,
        "kunstformen_plate": 61,
        "challenger_plate": "Plate 117, Fig. 3",
        "field_name": "Q(phi)",
        "notes": (
            "Hollow regular dodecahedral skeleton with twelve pentagonal faces over "
            "Q(phi), polar dual of Circogonia icosahedra; exact dihedral spread s = 4/5."
        ),
    },
    {
        "key": "hexacontium_asteracanthion",
        "species": "Hexacontium asteracanthion",
        "order_taxon": "Spumellaria (Cubosphaerida)",
        "polyhedron_key": "hexahedron",
        "schoenflies": "O_h",
        "group_order": 48,
        "kunstformen_plate": 91,
        "challenger_plate": "Plate 24",
        "field_name": "Q",
        "notes": (
            "Concentric triaxial siliceous spheres pierced by six mutually orthogonal "
            "radial spines along the cubic/octahedral axes (O_h, dihedral spread s = 1)."
        ),
    },
)


def _specimen_from_spec(spec: dict[str, object]) -> RadiolarianSpecimen:
    """Build an exact ``RadiolarianSpecimen`` record from ``geometor.polyhedra``."""
    poly_key = str(spec["polyhedron_key"])
    reg = get_platonic_solid(poly_key)
    solid = build_catalog_solid(poly_key)
    v_cnt = len(solid.vertices)
    e_cnt = len(solid.edges)
    f_cnt = len(solid.faces)
    euler = v_cnt - e_cnt + f_cnt
    if euler != 2:
        raise ValueError(f"Expected Euler characteristic 2 for {poly_key}, got {euler}")

    # Compute exact edge quadrance and dihedral spread directly from Solid3D faces
    verts_tuples = tuple(v.to_tuple() for v in solid.vertices)
    e0 = solid.edges[0]
    p0 = verts_tuples[e0[0]]
    p1 = verts_tuples[e0[1]]
    edge_vec = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    edge_q = sp.simplify(quadrance_3d(edge_vec))

    # Find two adjacent faces sharing edge e0
    adj_faces = [f for f in solid.faces if e0[0] in f and e0[1] in f]
    if len(adj_faces) < 2:
        raise ValueError(f"Edge {e0} of {poly_key} has fewer than 2 incident faces")
    n0 = face_normal_3d(verts_tuples, adj_faces[0])
    n1 = face_normal_3d(verts_tuples, adj_faces[1])
    d_spread = sp.simplify(dihedral_spread_3d(n0, n1))

    circum_q = sp.simplify(quadrance_3d(p0))

    # Face centroid of adj_faces[0] gives exact inradius quadrance for a regular solid
    f0_pts = [verts_tuples[idx] for idx in adj_faces[0]]
    n_f = len(f0_pts)
    fc = (
        sp.simplify(sum(pt[0] for pt in f0_pts) / n_f),
        sp.simplify(sum(pt[1] for pt in f0_pts) / n_f),
        sp.simplify(sum(pt[2] for pt in f0_pts) / n_f),
    )
    inrad_q = sp.simplify(quadrance_3d(fc))

    # Cross-check against Platonic registry exact dihedral spread
    if sp.simplify(d_spread - reg.dihedral_spread) != 0:
        raise ValueError(
            f"Dihedral spread mismatch for {poly_key}: {d_spread} != {reg.dihedral_spread}"
        )

    return RadiolarianSpecimen(
        key=str(spec["key"]),
        species=str(spec["species"]),
        order_taxon=str(spec["order_taxon"]),
        polyhedron_key=poly_key,
        schoenflies=str(spec["schoenflies"]),
        group_order=int(spec["group_order"]),
        kunstformen_plate=int(spec["kunstformen_plate"]),
        challenger_plate=str(spec["challenger_plate"]),
        field_name=str(spec["field_name"]),
        vertices=v_cnt,
        edges=e_cnt,
        faces=f_cnt,
        euler_characteristic=euler,
        dihedral_spread=d_spread,
        edge_quadrance=edge_q,
        circumradius_quadrance=circum_q,
        inradius_quadrance=inrad_q,
        notes=str(spec["notes"]),
    )


def get_radiolarian_catalog() -> tuple[RadiolarianSpecimen, ...]:
    """Return all canonical exact polyhedral radiolarian specimens."""
    return tuple(_specimen_from_spec(spec) for spec in _SPECIMEN_SPECS)


def get_radiolarian_specimen(key: str) -> RadiolarianSpecimen:
    """Return a single ``RadiolarianSpecimen`` by catalog key.

    Args:
        key: Specimen key (e.g. ``"circogonia_icosahedra"``).

    Returns:
        Exact ``RadiolarianSpecimen`` record.

    Raises:
        KeyError: If ``key`` is not in the catalog.
    """
    for spec in _SPECIMEN_SPECS:
        if spec["key"] == key:
            return _specimen_from_spec(spec)
    raise KeyError(f"Unknown radiolarian specimen key: {key!r}")


def build_radiolarian_solid(
    key: str,
    *,
    hollow: bool = True,
    aperture: sp.Expr = sp.Rational(3, 5),
    shell: sp.Expr = sp.Rational(4, 5),
) -> Solid3D:
    """Construct the exact symbolic ``Solid3D`` skeleton for a radiolarian specimen.

    When ``hollow=True`` (default), applies ``geometor.polyhedra.vacuate`` to
    produce the exact hollow siliceous fenestrated shell (*Corpus Vacuum*).

    Args:
        key: Specimen key in ``get_radiolarian_catalog()``.
        hollow: Whether to vacuate the solid into a fenestrated hollow shell.
        aperture: Exact rational aperture factor in ``(0, 1)``.
        shell: Exact rational concentric inner-shell factor in ``(0, 1)``.

    Returns:
        Exact symbolic ``Solid3D`` model.
    """
    spec = get_radiolarian_specimen(key)
    solid = build_catalog_solid(spec.polyhedron_key)
    if hollow:
        return vacuate(solid, aperture=aperture, shell=shell)
    return solid


def build_callimitra_model() -> Solid3D:
    """Construct the exact tetrahedral ``Solid3D`` skeleton of *Callimitra carolotae*."""
    return build_radiolarian_solid(
        "callimitra_carolotae",
        hollow=True,
        aperture=sp.Rational(2, 3),
        shell=sp.Rational(5, 6),
    )


def prove_plateau_tetrahedral_angle() -> PlateauTetrahedralProof:
    """Prove the exact Maraldi–Plateau central angle for *Callimitra carolotae*.

    Uses exact rational tetrahedral vertices ``(1, 1, 1)``, ``(1, -1, -1)``,
    ``(-1, 1, -1)``, ``(-1, -1, 1)`` centered at the origin ``(0, 0, 0)``.

    Returns:
        Verified ``PlateauTetrahedralProof`` containing ``cos_maraldi = -1/3``
        and ``maraldi_spread = 8/9``.
    """
    v0 = sp.Matrix([1, 1, 1])
    v1 = sp.Matrix([1, -1, -1])
    dot_val = sp.simplify(v0.dot(v1))
    q_v = sp.simplify(v0.dot(v0))
    cos_val = sp.simplify(dot_val / q_v)
    spread_val = sp.simplify(1 - cos_val**2)

    tet = get_platonic_solid("tetrahedron")
    d_spread = sp.simplify(tet.dihedral_spread)

    proved = (
        cos_val == sp.Rational(-1, 3)
        and spread_val == sp.Rational(8, 9)
        and d_spread == sp.Rational(8, 9)
    )
    return PlateauTetrahedralProof(
        center_to_vertex_dot=dot_val,
        vertex_quadrance=q_v,
        cos_maraldi=cos_val,
        maraldi_spread=spread_val,
        dihedral_spread=d_spread,
        proved=proved,
    )


def prove_euler_goldberg_obstruction() -> EulerGoldbergProof:
    r"""Prove symbolically that a closed sphere cannot consist purely of hexagons.

    For any convex/spherical trivalent polyhedral mesh (degree 3 at every vertex,
    as in Plateau foam junctions and *Aulonia hexagona*, Taf. 1):

    .. math::

       V - E + F = 2, \\qquad 3V = 2E, \\qquad 2E = \\sum_{k \\ge 3} k F_k

    Multiplying Euler's formula by 6 yields:

    .. math::

       \\sum_{k \\ge 3} (6 - k) F_k = 12.

    If only hexagons (:math:`k = 6`) are present, the left-hand side collapses
    identically to ``0 != 12``. For a cage composed purely of pentagons and
    hexagons, exactly :math:`F_5 = 12` pentagons are forced regardless of the
    number of hexagons :math:`F_6`.

    Returns:
        Verified ``EulerGoldbergProof`` with exact Goldberg polyhedron examples
        ``(F_5, F_6, V, E, F)``.
    """
    f3, f4, f5, f6, f7 = sp.symbols("F_3 F_4 F_5 F_6 F_7", integer=True, nonnegative=True)
    f_total = f3 + f4 + f5 + f6 + f7
    two_e = 3 * f3 + 4 * f4 + 5 * f5 + 6 * f6 + 7 * f7
    e_expr = two_e / sp.Integer(2)
    v_expr = two_e / sp.Integer(3)

    # 6 * (V - E + F) simplifies identically to 3*F_3 + 2*F_4 + F_5 - F_7
    six_chi = sp.simplify(6 * (v_expr - e_expr + f_total))
    expected_defect = 3 * f3 + 2 * f4 + f5 - f7
    pure_hex = sp.simplify(six_chi.subs({f3: 0, f4: 0, f5: 0, f7: 0}))

    # Canonical trivalent icosahedral Goldberg cages (12 pentagons + 10*(T-1) hexagons)
    examples: list[tuple[int, int, int, int, int]] = []
    for t_num in (1, 3, 4, 7, 9, 12):
        f5_n = 12
        f6_n = 10 * (t_num - 1)
        f_n = f5_n + f6_n
        e_n = (5 * f5_n + 6 * f6_n) // 2
        v_n = (2 * e_n) // 3
        if v_n - e_n + f_n != 2:
            raise ValueError(f"Euler check failed for Goldberg T={t_num}")
        examples.append((f5_n, f6_n, v_n, e_n, f_n))

    proved = sp.simplify(six_chi - expected_defect) == 0 and pure_hex == 0
    return EulerGoldbergProof(
        euler_formula=sp.simplify(v_expr - e_expr + f_total),
        face_defect_sum=six_chi,
        pure_hexagonal_rhs=pure_hex,
        minimum_pentagons_for_hex_pent_cage=12,
        goldberg_examples=tuple(examples),
        proved=proved,
    )


def prove_crystallographic_restriction() -> CrystallographicRestrictionProof:
    r"""Prove the 3D crystallographic restriction theorem symbolically.

    A proper rotation :math:`R` of order :math:`n` fixing a 3D Bravais lattice
    must be conjugate to an integer matrix in :math:`GL(3, \\mathbb{Z})`, hence
    its trace :math:`\\operatorname{tr}(R) = 1 + 2\\cos(2\\pi/n)` must be an
    integer. Evaluating :math:`1 + 2\\cos(2\\pi/n)` exactly over algebraic number
    fields proves that only :math:`n \in \{1, 2, 3, 4, 6\}` yield integer traces,
    whereas :math:`n = 5` yields :math:`1 + 2\cos(2\pi/5) = \phi \notin \mathbb{Z}`
    (since :math:`2\cos(2\pi/5) = \phi^{-1} = (\sqrt{5}-1)/2`).

    Returns:
        Verified ``CrystallographicRestrictionProof``.
    """
    test_orders = (1, 2, 3, 4, 5, 6, 7, 8, 10, 12)
    traces: dict[int, sp.Expr] = {}
    allowed: list[int] = []
    forbidden: list[int] = []

    for n in test_orders:
        tr = sp.simplify(1 + 2 * sp.cos(2 * sp.pi / n))
        traces[n] = tr
        if tr.is_integer is True:
            allowed.append(n)
        else:
            forbidden.append(n)

    five_tr = traces[5]
    # Exact algebraic identity: 1 + 2*cos(2*pi/5) == PHI
    five_matches_phi = sp.simplify(five_tr - PHI) == 0
    proved = (
        tuple(allowed) == (1, 2, 3, 4, 6)
        and 5 in forbidden
        and five_matches_phi
        and not bool(five_tr.is_integer)
    )
    return CrystallographicRestrictionProof(
        allowed_orders=tuple(allowed),
        forbidden_sample_orders=tuple(forbidden),
        traces_by_order=traces,
        fivefold_trace=five_tr,
        fivefold_is_integer=bool(five_tr.is_integer),
        proved=proved,
    )


def render_radiolarian_svg(
    key: str,
    *,
    hollow: bool = True,
    yaw_deg: float = 34.0,
    pitch_deg: float = 24.0,
    style: str = "elemental",
    graphic_id: str | None = None,
) -> str:
    """Render an exact ``.euclid-graphic`` 3D SVG for a radiolarian specimen.

    Args:
        key: Specimen key in ``get_radiolarian_catalog()``.
        hollow: Whether to render the vacuated fenestrated skeleton.
        yaw_deg: Camera yaw in degrees.
        pitch_deg: Camera pitch in degrees.
        style: ``geometor.polyhedra`` SVG style (default ``"elemental"``).
        graphic_id: Optional SVG ``data-graphic-id`` attribute.

    Returns:
        Valid XML SVG string with ``class="euclid-graphic"``.
    """
    solid = build_radiolarian_solid(key, hollow=hollow)
    gid = graphic_id or f"haeckel-{key.replace('_', '-')}"
    return render_solid_svg(
        solid,
        yaw_deg=yaw_deg,
        pitch_deg=pitch_deg,
        style=style,
        graphic_id=gid,
    )
