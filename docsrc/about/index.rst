:navigation: header
:order: 20
:nav_title: About

=====
About
=====

.. rubric:: Extracting Historical Semantic Knowledge & Repurposing It for Exact Symbolic Reasoning

About This Edition
------------------

Exact symbolic promorphology, polyhedral radiolaria, and archival Book Codex of Ernst Haeckel's Kunstformen der Natur (1899-1904)

Digital Edition of *Art Forms in Nature* (Ernst Haeckel), structured under :ref:`kunstformen_der_natur-index` with prosopographical, source, and bibliographic apparatus in :ref:`persons`, :ref:`sources`, and :ref:`bibliography`.


The GEOMETOR Mission
--------------------

The GEOMETOR project, directed by **phi ARCHITECT**, is dedicated to the systematic recovery, exact formalization, and dynamic re-expression of foundational geometric and philosophical knowledge:

- **Extracting Historical Semantic Knowledge**: Recovering the deductive structure of classical geometric, axiomatic, and philosophical works—elevating verbatim primary prose, primary-source folio scans (``publish folio``), and calibrated ``.euclid-graphic`` diagrams into addressable semantic graphs.
- **Exact Symbolic Grounding (``geometor.model``)**: Anchoring geometric constructions in 100% exact symbolic algebra (``SymPy``) and Rational Trigonometry invariants over closed-form radical fields.
- **Repurposing Knowledge Across Mediums**: Deploying extracted structures across multi-track **Digital Editions**, EPUB 3 volumes, computable canons, interactive SVG laboratories, and visual broadcasts.

Sources, Provenance & Repository Architecture
---------------------------------------------

- **Python Package**: ``src/geometor/haeckel/`` (Python 3.13)
- **Digital Edition Track**: ``docsrc/kunstformen_der_natur/`` (``:layout: book``)
- **Edition Structure Map**: ``resources/kunstformen_der_natur/structure_map.json``
- **Archival PDFs & Folios**: ``resources/kunstformen_der_natur/pdfs/`` (parsed via ``publish folio-ingest``)
- **Scholarly Apparatus**: ``resources/persons.json``, ``resources/citations.json``, ``resources/glossary.json``
- **Automated Verification**: ``tests/`` (``pytest`` + ``ruff``) and ``docsrc/`` (``publish build``)
