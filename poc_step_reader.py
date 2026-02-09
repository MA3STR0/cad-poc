"""PoC Step 1: STEP file reader and geometry analyzer.

Imports a STEP file and extracts:
- Bounding box dimensions
- Face count and surface type breakdown
- Hole detection (cylindrical faces)
- Edge and vertex counts

Outputs a JSON geometry report.
"""

import json
import sys
from collections import Counter

from build123d import import_step
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import (
    GeomAbs_BezierSurface,
    GeomAbs_BSplineSurface,
    GeomAbs_Cone,
    GeomAbs_Cylinder,
    GeomAbs_OtherSurface,
    GeomAbs_Plane,
    GeomAbs_Sphere,
    GeomAbs_SurfaceOfExtrusion,
    GeomAbs_SurfaceOfRevolution,
    GeomAbs_Torus,
)

SURFACE_TYPE_NAMES = {
    GeomAbs_Plane: "Plane",
    GeomAbs_Cylinder: "Cylinder",
    GeomAbs_Cone: "Cone",
    GeomAbs_Sphere: "Sphere",
    GeomAbs_Torus: "Torus",
    GeomAbs_BezierSurface: "Bezier",
    GeomAbs_BSplineSurface: "BSpline",
    GeomAbs_SurfaceOfRevolution: "Revolution",
    GeomAbs_SurfaceOfExtrusion: "Extrusion",
    GeomAbs_OtherSurface: "Other",
}


def classify_face(face):
    """Return the surface type name for a build123d Face."""
    adaptor = BRepAdaptor_Surface(face.wrapped)
    stype = adaptor.GetType()
    return SURFACE_TYPE_NAMES.get(stype, f"Unknown({stype})")


def detect_holes(faces):
    """Find cylindrical faces that likely represent holes.

    Returns list of dicts with radius and axis info.
    """
    holes = []
    for face in faces:
        adaptor = BRepAdaptor_Surface(face.wrapped)
        if adaptor.GetType() == GeomAbs_Cylinder:
            cyl = adaptor.Cylinder()
            radius = cyl.Radius()
            loc = cyl.Location()
            axis = cyl.Axis().Direction()
            holes.append({
                "radius_mm": round(radius, 3),
                "diameter_mm": round(radius * 2, 3),
                "center": [round(loc.X(), 3), round(loc.Y(), 3), round(loc.Z(), 3)],
                "axis": [round(axis.X(), 3), round(axis.Y(), 3), round(axis.Z(), 3)],
            })
    return holes


def analyze_step(filepath):
    """Analyze a STEP file and return a geometry report dict."""
    print(f"Importing {filepath}...")
    part = import_step(filepath)

    # Bounding box
    bb = part.bounding_box()
    dims = {
        "x": round(bb.max.X - bb.min.X, 2),
        "y": round(bb.max.Y - bb.min.Y, 2),
        "z": round(bb.max.Z - bb.min.Z, 2),
    }

    # Faces
    faces = part.faces()
    surface_types = Counter(classify_face(f) for f in faces)

    # Holes
    holes = detect_holes(faces)
    # Deduplicate holes by radius (group nearby radii)
    unique_radii = Counter(h["diameter_mm"] for h in holes)

    # Edges and vertices
    edges = part.edges()
    vertices = part.vertices()

    report = {
        "file": filepath,
        "bounding_box_mm": dims,
        "bounding_box_sorted": sorted(dims.values(), reverse=True),
        "topology": {
            "faces": len(faces),
            "edges": len(edges),
            "vertices": len(vertices),
        },
        "surface_types": dict(surface_types.most_common()),
        "cylindrical_features": {
            "total_cylindrical_faces": surface_types.get("Cylinder", 0),
            "unique_diameters_mm": dict(unique_radii.most_common()),
            "details": holes[:20],  # limit output
        },
        "volume_mm3": round(part.volume, 2) if hasattr(part, "volume") else None,
    }
    return report


if __name__ == "__main__":
    filepath = sys.argv[1] if len(sys.argv) > 1 else "input/example.stp"
    report = analyze_step(filepath)

    print("\n" + "=" * 60)
    print("GEOMETRY REPORT")
    print("=" * 60)
    print(json.dumps(report, indent=2))

    # Quick validation against expected dimensions (~226.5 x 201 x ~50mm)
    dims_sorted = report["bounding_box_sorted"]
    print(f"\nDimensions (sorted): {dims_sorted[0]} x {dims_sorted[1]} x {dims_sorted[2]} mm")
    print(f"Expected approx:     226.5 x 201 x 50 mm")
