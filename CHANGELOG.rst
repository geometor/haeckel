=========
changelog
=========


0.1.1 (2026-12-08)
------------------

- **fixed**: Added cover ``0009.g1.jpg`` (preserving natural chromatic tones) and scrubbed Deckblatt ``(folio 0xxx)`` leaks across resource folios; verified zero-diff ``publish assemble --check`` and clean HTML + EPUB 3.

0.1.0 (2026-12-07)
------------------

- Complete Digital Scriptorium Book Codex of Ernst Haeckel's *Kunstformen der Natur* (1899–1904) and 1904 *Supplement-Heft* (109 canonical units: 1899 *Vorwort*, 100 true-color Adolf Giltsch plates across 10 Decades, and 8 *Supplement-Heft* sections including all 4 systematic/promorphological tables) compiled deterministically from 423 Smithsonian / BHL archival folio scans.
- Implemented exact symbolic geometry engine (``radiolaria.py``, ``promorphology.py``, ``figures.py``) over :math:`\mathbb{Q}`, :math:`\mathbb{Q}(\sqrt{2})`, :math:`\mathbb{Q}(\sqrt{3})`, and :math:`\mathbb{Q}(\phi)` with calibrated 3D ``.euclid-graphic`` companion SVGs and symbolic proofs of the Euler–Goldberg spherical obstruction, crystallographic restriction theorem, and Maraldi–Plateau tetrahedral angle.
- Verified with 7 passing pytest suites, 0 ruff lint errors, 0 title-parity issues, 1560/1560 folio links resolved, and 0 Sphinx build warnings.
