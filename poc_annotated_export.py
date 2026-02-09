"""Unified PoC: STEP to Annotated PDF Export.

Complete pipeline that:
1. Loads a STEP file
2. Analyzes geometry (bounding box, holes, surface types)
3. Creates annotated 2D views with dimensions
4. Exports to a multi-page PDF

Usage:
    python poc_annotated_export.py examples/example.stp
    # Output: examples/example_annotated.pdf
"""

import os
import sys
from pathlib import Path

from svglib.svglib import svg2rlg
from reportlab.graphics import renderPDF
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from poc_step_reader import analyze_step
from poc_2d_projection import export_multiview


def load_and_analyze(step_path: str) -> dict:
    """Load STEP file and extract geometry info.

    Returns a dict with bounding box, hole info, surface types, etc.
    """
    return analyze_step(step_path)


def generate_annotated_views(step_path: str, output_dir: str) -> list[str]:
    """Generate SVG views with dimension annotations.

    Creates front, top, right, left, and isometric views.
    Each SVG is automatically annotated with dimensions by poc_2d_projection.

    Returns list of generated SVG file paths.
    """
    from build123d import import_step

    print(f"Importing {step_path} for view generation...")
    part = import_step(step_path)
    print("Import complete. Generating annotated views...")

    paths = export_multiview(part, output_dir)
    return list(paths.values())


def export_pdf(svg_paths: list[str], output_path: str, title: str = None) -> str:
    """Combine annotated SVGs into a single PDF.

    Uses svglib + reportlab for pure-Python PDF generation.
    Each SVG becomes a separate page, scaled to fit A4.
    """
    print(f"\nGenerating PDF: {output_path}")

    page_width, page_height = A4
    margin = 40  # points

    c = canvas.Canvas(output_path, pagesize=A4)

    for i, svg_path in enumerate(svg_paths):
        if not os.path.exists(svg_path):
            print(f"  Warning: {svg_path} not found, skipping")
            continue

        view_name = Path(svg_path).stem.replace("view_", "").title()
        print(f"  Adding page {i+1}: {view_name} view")

        # Convert SVG to reportlab drawing
        drawing = svg2rlg(svg_path)
        if drawing is None:
            print(f"  Warning: Could not parse {svg_path}, skipping")
            continue

        # Calculate scale to fit on page with margins
        available_width = page_width - 2 * margin
        available_height = page_height - 2 * margin - 50  # extra space for title

        scale_x = available_width / drawing.width if drawing.width > 0 else 1
        scale_y = available_height / drawing.height if drawing.height > 0 else 1
        scale = min(scale_x, scale_y, 1.0)  # don't upscale

        # Apply scale
        drawing.width *= scale
        drawing.height *= scale
        drawing.scale(scale, scale)

        # Center on page
        x = (page_width - drawing.width) / 2
        y = (page_height - drawing.height) / 2

        # Add title at top
        c.setFont("Helvetica-Bold", 14)
        page_title = f"{view_name} View"
        if title:
            page_title = f"{title} - {page_title}"
        c.drawCentredString(page_width / 2, page_height - 30, page_title)

        # Draw the SVG
        renderPDF.draw(drawing, c, x, y - 20)

        c.showPage()

    c.save()
    print(f"  PDF saved: {output_path}")
    return output_path


def main(step_path: str, output_path: str = None) -> str:
    """Main entry point - STEP to annotated PDF.

    Args:
        step_path: Path to input STEP file
        output_path: Optional output PDF path. Defaults to <step_name>_annotated.pdf

    Returns:
        Path to generated PDF
    """
    step_path = Path(step_path)
    if not step_path.exists():
        raise FileNotFoundError(f"STEP file not found: {step_path}")

    # Default output path
    if output_path is None:
        output_path = step_path.with_name(step_path.stem + "_annotated.pdf")
    output_path = Path(output_path)

    # Output directory for intermediate SVGs
    output_dir = str(step_path.parent)

    print("=" * 60)
    print("STEP to Annotated PDF Export")
    print("=" * 60)
    print(f"Input:  {step_path}")
    print(f"Output: {output_path}")
    print()

    # Step 1: Analyze geometry
    print("Step 1: Analyzing geometry...")
    report = load_and_analyze(str(step_path))

    dims = report["bounding_box_sorted"]
    print(f"  Bounding box: {dims[0]} x {dims[1]} x {dims[2]} mm")
    print(f"  Faces: {report['topology']['faces']}")
    print(f"  Cylindrical features: {report['cylindrical_features']['total_cylindrical_faces']}")
    print()

    # Step 2: Generate annotated views
    print("Step 2: Generating annotated views...")
    svg_paths = generate_annotated_views(str(step_path), output_dir)
    print(f"  Generated {len(svg_paths)} SVG views")
    print()

    # Step 3: Export to PDF
    print("Step 3: Exporting to PDF...")
    title = step_path.stem.replace("_", " ").title()
    pdf_path = export_pdf(svg_paths, str(output_path), title)

    print()
    print("=" * 60)
    print("COMPLETE")
    print("=" * 60)
    print(f"PDF output: {pdf_path}")

    return str(pdf_path)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python poc_annotated_export.py <step_file> [output_pdf]")
        print("Example: python poc_annotated_export.py examples/example.stp")
        sys.exit(1)

    step_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None

    try:
        main(step_file, output_file)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
