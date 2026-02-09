# CAD Drawing Automation: Feasibility Assessment

## Goal

Given a STEP file of a stamped sheet metal part, auto-generate a 2D technical drawing (PDF) with GD&T annotations, using AI trained on ~20 similar drawings.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Generate annotated PDF from a STEP file
python poc_annotated_export.py input/example.stp output/example_annotated.pdf
```

## PoC Results

### What works (proven)

| Capability | Status | Evidence |
|---|---|---|
| STEP import + geometry extraction | **Works** | Imported 540-face CATIA part, extracted bounding box (226.5 x 92 x 74mm), surface types, hole detection |
| 2D orthographic projections | **Works** | Generated front/top/right/isometric SVGs with visible + hidden line separation |
| Dimension annotations | **Works** | Auto-adds bounding box dimensions and diameter callouts to SVG views |
| PDF export | **Works** | Combines annotated SVGs into multi-page A4 PDF |
| Parametric STEP generation | **Works** | Generated plate-with-holes from parameters, round-trip validated |
| Surface type classification | **Works** | Correctly identifies planes, cylinders, BSplines, tori, extrusions |
| Hole detection | **Works** | Identified 142 cylindrical features with diameters and axis orientations |

### What doesn't work (gaps)

| Capability | Status | Notes |
|---|---|---|
| GD&T symbol rendering | **No open-source solution** | No library generates proper GD&T frames, datum labels, or tolerance callouts in SVG/PDF |
| PMI extraction from STEP | **Not applicable** | The example STEP file contains zero GD&T/PMI data — all tolerancing was added manually in CATIA's drafting module |
| Drawing title blocks | **Not built-in** | Would need custom SVG templating |
| PDF output matching CATIA quality | **Not feasible** | Open-source output is technically accurate but visually far from production drawings |

## File Structure

```
cad-poc/
├── poc_annotated_export.py   # Main script: STEP → annotated PDF
├── poc_step_reader.py        # Geometry analysis module
├── poc_2d_projection.py      # SVG view generation module
├── poc_parametric.py         # Parametric STEP generation (standalone)
├── dimensions.py             # SVG dimension annotation library
├── requirements.txt          # Python dependencies
├── README.md                 # Quick start guide
├── PROJECT.md                # This file (detailed documentation)
├── input/
│   └── example.stp           # Input sample (CATIA V5 STEP)
└── output/
    ├── example_annotated.pdf # Generated annotated PDF
    ├── example.pdf           # Reference technical drawing with GD&T
    ├── example.jt            # JT format sample (for future reference)
    ├── view_*.svg            # Generated SVG views
    ├── view_*.png            # PNG exports of views
    └── parametric_output.stp # Generated parametric STEP example
```

## Architecture

The unified PoC (`poc_annotated_export.py`) orchestrates the full pipeline:

```
STEP file
    ↓
analyze_step()         ← poc_step_reader.py
    ↓
export_multiview()     ← poc_2d_projection.py
    ↓
annotate_svg()         ← dimensions.py
    ↓
export_pdf()           ← svglib + reportlab
    ↓
Annotated PDF output
```

## Tech Stack

| Component | Choice | Rationale |
|---|---|---|
| Language | Python 3.11+ | build123d, cadquery, ML libraries all Python-native |
| CAD kernel | build123d (OpenCASCADE) | Proven in PoC. Handles complex CATIA STEP files. Active community. |
| SVG dimensions | Custom (dimensions.py) | ISO-style dimension lines, arrows, diameter callouts |
| PDF export | svglib + reportlab | Pure Python, no external dependencies |
| AI/ML | Claude API | GD&T suggestion from geometry features + reference drawings |

## Recommended Scope: "Drawing Preparation Assistant"

Full drafter replacement is not feasible. The realistic value proposition is a **drafter-assist tool** that accelerates the manual drawing process:

### Phase 1: Geometry Analysis API
- Import STEP file, extract geometry report (bounding box, hole locations/diameters, surface types)
- Classify part type (bracket, plate, formed part, etc.) using AI on geometry features
- Output structured JSON that feeds into downstream tools

### Phase 2: Draft View Generation
- Generate standard orthographic views (front/top/right/iso) as SVGs
- Auto-select best projection angle based on part orientation
- Provide as starting point for CATIA drafting — drafter imports SVG references rather than setting up views from scratch

### Phase 3: AI-Suggested GD&T
- Train on ~20 annotated drawing PDFs to learn tolerance patterns for similar parts
- Given a new part's geometry report, suggest: which features get toleranced, what datum scheme to use, typical tolerance values
- Output as structured data (JSON), not rendered symbols — drafter applies suggestions in CATIA

### Phase 4: Template-Driven Parametric Generation
- For parts that are dimensional variants of known templates, generate STEP files from parameters
- Pre-populate drawing templates with known GD&T for the part family

## Deployment Options

`cadquery-ocp` (the OpenCASCADE Python bindings) is ~400-500MB installed. This rules out standard Lambda (250MB zip limit).

| Option | Pros | Cons |
|---|---|---|
| **ECS Fargate (recommended)** | ~1GB Docker image, scales to zero, no cold start penalty for long jobs, simple | Per-second billing even if idle (mitigated by scale-to-zero) |
| Lambda Container Images | Up to 10GB, serverless billing | 15-30s cold starts with large OCC image, 15min max runtime |
| Lambda + SQS + Fargate | Serverless API layer, heavy processing offloaded | More infrastructure complexity |

## Constraints and Risks

### Technical
- **STEP file variability**: PoC tested one CATIA V5 file. Other CAD systems (Creo, SolidWorks, NX) export slightly different STEP flavors. Need to test with more files.
- **BSpline-heavy geometry**: 215/540 faces are BSplines. 2D projection works but produces dense SVGs. May need simplification for clean drawings.
- **Degenerate edge handling**: Some projected edges produce zero-length arcs that crash the SVG exporter. The PoC works around this but it's fragile.
- **No GD&T rendering**: The biggest gap. Any solution requires either custom SVG templating or integrating with a CAD system that has drafting capabilities.

### Data
- **20 training drawings is small**: Fine for pattern-matching (Claude can few-shot from examples) but not enough for traditional ML.
- **PDF → structured GD&T extraction is hard**: Extracting datum labels, tolerance values, and feature associations from scanned/vector PDFs requires significant parsing effort.

### Business
- **ROI depends on volume**: Tool saves ~30-60% of drafting time per part. Needs >50 parts/month to justify development cost.
- **CATIA dependency remains**: Drafter still needs CATIA for final drawing. This tool doesn't eliminate the CAD license.

## Future: JT Export

JT export is not possible with open-source tools (Siemens proprietary). Options for later:
- CAD Exchanger SDK (commercial)
- HOOPS Exchange (commercial)
- Siemens NX API (requires NX license)

For now, PDF is the viable open-source output format.
