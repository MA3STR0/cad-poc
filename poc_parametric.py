"""PoC Step 3: Parametric STEP generation.

Generates a simplified stamped sheet metal plate with holes from parameters,
exports as STEP, then re-imports to validate the round-trip.
"""

import json
import sys

from build123d import (
    Align,
    Box,
    Cylinder,
    Location,
    Part,
    Vector,
    export_step,
    import_step,
)


def generate_plate(
    length=226.5,
    width=92.0,
    thickness=2.0,
    holes=None,
    flange_height=15.0,
    flange_inset=5.0,
):
    """Generate a parametric plate with holes and edge flanges.

    Args:
        length: plate length in mm
        width: plate width in mm
        thickness: sheet metal thickness in mm
        holes: list of dicts with keys: x, y, diameter
        flange_height: height of edge flanges in mm
        flange_inset: distance flanges are inset from edges in mm

    Returns:
        build123d Part
    """
    if holes is None:
        holes = [
            {"x": 30, "y": 20, "diameter": 10},
            {"x": 30, "y": 72, "diameter": 10},
            {"x": 113, "y": 46, "diameter": 16},
            {"x": 196, "y": 20, "diameter": 12},
            {"x": 196, "y": 72, "diameter": 12},
        ]

    # Base plate
    plate = Part() + Box(length, width, thickness)

    # Punch holes
    for h in holes:
        hole = Cylinder(
            h["diameter"] / 2,
            thickness * 3,
            align=(Align.CENTER, Align.CENTER, Align.CENTER),
        )
        hole = hole.locate(Location(Vector(h["x"] - length / 2, h["y"] - width / 2, 0)))
        plate = plate - hole

    # Add flanges along long edges (simplified stamped features)
    flange_length = length - 2 * flange_inset
    # Front flange
    front_flange = Box(flange_length, thickness, flange_height)
    front_flange = front_flange.locate(
        Location(Vector(0, -width / 2 + thickness / 2, flange_height / 2 + thickness / 2))
    )
    plate = plate + front_flange

    # Back flange
    back_flange = Box(flange_length, thickness, flange_height)
    back_flange = back_flange.locate(
        Location(Vector(0, width / 2 - thickness / 2, flange_height / 2 + thickness / 2))
    )
    plate = plate + back_flange

    return plate


def main():
    output_file = sys.argv[1] if len(sys.argv) > 1 else "parametric_output.stp"

    print("Generating parametric plate...")
    part = generate_plate()

    bb = part.bounding_box()
    dims = {
        "x": round(bb.max.X - bb.min.X, 2),
        "y": round(bb.max.Y - bb.min.Y, 2),
        "z": round(bb.max.Z - bb.min.Z, 2),
    }
    print(f"  Bounding box: {dims['x']} x {dims['y']} x {dims['z']} mm")
    print(f"  Faces: {len(part.faces())}")
    print(f"  Volume: {round(part.volume, 2)} mm^3")

    # Export STEP
    print(f"\nExporting to {output_file}...")
    export_step(part, output_file)
    print("  Export complete.")

    # Re-import to validate round-trip
    print(f"\nRe-importing {output_file} to validate...")
    reimported = import_step(output_file)
    bb2 = reimported.bounding_box()
    dims2 = {
        "x": round(bb2.max.X - bb2.min.X, 2),
        "y": round(bb2.max.Y - bb2.min.Y, 2),
        "z": round(bb2.max.Z - bb2.min.Z, 2),
    }
    print(f"  Re-imported bounding box: {dims2['x']} x {dims2['y']} x {dims2['z']} mm")
    print(f"  Re-imported faces: {len(reimported.faces())}")

    # Validate round-trip
    match = dims == dims2
    print(f"\n  Round-trip validation: {'PASS' if match else 'FAIL'}")

    report = {
        "output_file": output_file,
        "original": {"bounding_box_mm": dims, "faces": len(part.faces()), "volume_mm3": round(part.volume, 2)},
        "reimported": {"bounding_box_mm": dims2, "faces": len(reimported.faces())},
        "round_trip_pass": match,
    }
    print(f"\n{json.dumps(report, indent=2)}")


if __name__ == "__main__":
    main()
