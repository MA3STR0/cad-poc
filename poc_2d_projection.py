"""PoC Step 2: Generate 2D projected views (SVG) from a STEP file.

Creates front, top, right, and isometric orthographic projections
using build123d's project_to_viewport() and ExportSVG.
"""

import sys
from build123d import import_step, ExportSVG, LineType, Color
from dimensions import annotate_svg

def compute_views(part):
    """Compute view definitions based on the part's actual bounding box center.

    Uses the part's coordinate system:
      X = 226.5mm (long axis) → front view looks along X
      Y = 92mm (width) → left/right views look along Y
      Z = 74mm (height) → top view looks along Z
    """
    bb = part.bounding_box()
    cx = (bb.min.X + bb.max.X) / 2
    cy = (bb.min.Y + bb.max.Y) / 2
    cz = (bb.min.Z + bb.max.Z) / 2
    d = 2000  # distance from center (large enough for orthographic)

    print(f"  Part center: ({cx:.1f}, {cy:.1f}, {cz:.1f})")
    print(f"  Part size: {bb.max.X - bb.min.X:.1f} x {bb.max.Y - bb.min.Y:.1f} x {bb.max.Z - bb.min.Z:.1f}")

    return {
        "front": {
            "origin": (cx + d, cy, cz),  # looking along -X
            "up": (0, 0, 1),
        },
        "left": {
            "origin": (cx, cy - d, cz),  # looking along +Y
            "up": (0, 0, 1),
        },
        "right": {
            "origin": (cx, cy + d, cz),  # looking along -Y
            "up": (0, 0, 1),
        },
        "top": {
            "origin": (cx, cy, cz + d),  # looking down along -Z
            "up": (0, -1, 0),
        },
        "isometric": {
            "origin": (cx + d, cy - d, cz + d),
            "up": (0, 0, 1),
        },
    }


def export_view(part, view_name, view_config, output_dir="."):
    """Project and export a single view to SVG."""
    print(f"  Projecting {view_name} view...")

    visible, hidden = part.project_to_viewport(
        viewport_origin=view_config["origin"],
        viewport_up=view_config["up"],
    )

    print(f"    Visible edges: {len(visible)}, Hidden edges: {len(hidden)}")

    svg = ExportSVG(scale=1, margin=5)
    svg.add_layer("visible", line_weight=0.3)
    svg.add_layer(
        "hidden",
        line_weight=0.15,
        line_type=LineType.DASHED,
        line_color=Color(0.5, 0.5, 0.5),
    )

    # Some projected edges have degenerate arcs (start==end) that crash
    # svgpathtools. Add edges individually, skipping failures.
    skipped = 0
    for edge_list, layer in [(visible, "visible"), (hidden, "hidden")]:
        for edge in edge_list:
            try:
                svg.add_shape(edge, layer=layer)
            except (AssertionError, Exception):
                skipped += 1
    if skipped:
        print(f"    Skipped {skipped} degenerate edges")

    outpath = f"{output_dir}/view_{view_name}.svg"
    svg.write(outpath)

    # Add dimension annotations
    annotate_svg(outpath)
    print(f"    Saved (with dimensions): {outpath}")
    return outpath


def export_multiview(part, output_dir="."):
    """Export all standard views to individual SVGs."""
    views = compute_views(part)
    paths = {}
    for name, config in views.items():
        paths[name] = export_view(part, name, config, output_dir)
    return paths


if __name__ == "__main__":
    filepath = sys.argv[1] if len(sys.argv) > 1 else "input/example.stp"
    print(f"Importing {filepath}...")
    part = import_step(filepath)
    print(f"Import complete. Generating views...")

    paths = export_multiview(part)

    print(f"\nGenerated {len(paths)} SVG views:")
    for name, path in paths.items():
        print(f"  {name}: {path}")
