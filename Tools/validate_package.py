#!/usr/bin/env python3
"""Structural validation for MSC Part Expansion assets (no game runtime required)."""
from __future__ import annotations
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSET_ROOT = ROOT / "Assets" / "MSCPartExpansion"
PARTS_DIR = ASSET_ROOT / "Parts"
TEXTURES_DIR = ASSET_ROOT / "Textures"
EXPECTED_PARTS = 8
REQUIRED_MAPS = ("", "_normal", "_roughness", "_height", "_metallicgloss")
errors: list[str] = []
notes: list[str] = []

with (ASSET_ROOT / "parts.json").open("r", encoding="utf-8") as f:
    parts = json.load(f)
if len(parts) != EXPECTED_PARTS:
    errors.append(f"Expected {EXPECTED_PARTS} parts, got {len(parts)}")

all_materials: set[str] = set()
summary = []
for part in parts:
    part_id = part["id"]
    obj_path = ASSET_ROOT / part["file"]
    if not obj_path.is_file():
        errors.append(f"Missing OBJ: {obj_path}")
        continue
    vertices = 0
    uvs = 0
    faces = 0
    material_names: set[str] = set()
    bad_indices = 0
    with obj_path.open("r", encoding="utf-8", errors="replace") as f:
        for line_no, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            bits = line.split()
            if bits[0] == "v":
                vertices += 1
            elif bits[0] == "vt":
                uvs += 1
            elif bits[0] == "usemtl" and len(bits) > 1:
                material_names.add(bits[1])
            elif bits[0] == "f":
                faces += 1
                for token in bits[1:]:
                    parts_idx = token.split("/")
                    try:
                        vi = int(parts_idx[0])
                        if vi == 0 or (vi > vertices) or (vi < 0 and abs(vi) > vertices):
                            bad_indices += 1
                        if len(parts_idx) > 1 and parts_idx[1]:
                            ti = int(parts_idx[1])
                            if ti == 0 or (ti > uvs) or (ti < 0 and abs(ti) > uvs):
                                bad_indices += 1
                    except (ValueError, IndexError):
                        bad_indices += 1
    if vertices < 3 or faces < 1:
        errors.append(f"{part_id}: empty or incomplete geometry")
    if bad_indices:
        errors.append(f"{part_id}: {bad_indices} invalid face indices")
    if not material_names:
        errors.append(f"{part_id}: no usemtl entries")
    all_materials.update(material_names)
    summary.append({"id": part_id, "vertices": vertices, "faces": faces, "materials": len(material_names)})

for material in sorted(all_materials):
    for suffix in REQUIRED_MAPS:
        texture = TEXTURES_DIR / f"{material}{suffix}.png"
        if not texture.is_file():
            errors.append(f"Missing texture map: {texture.name}")
            continue
        try:
            with Image.open(texture) as im:
                if im.size != (1024, 1024):
                    errors.append(f"Wrong texture size {texture.name}: {im.size}")
                im.verify()
        except Exception as exc:
            errors.append(f"Invalid image {texture.name}: {exc}")

report = ["# MSC Part Expansion 0.3.0 — Asset Validation", "", f"Parts: {len(parts)}", f"Materials used: {len(all_materials)}", ""]
for item in summary:
    report.append(f"- {item['id']}: {item['vertices']} vertices, {item['faces']} faces, {item['materials']} materials")
report += ["", f"Texture maps checked: {len(all_materials) * len(REQUIRED_MAPS)}", f"Errors: {len(errors)}", ""]
if errors:
    report += ["## Errors"] + [f"- {e}" for e in errors]
else:
    report += ["Structural asset validation passed. This does not compile or launch the game mod."]
report_path = ROOT / "ASSET_VALIDATION.txt"
report_path.write_text("\n".join(report) + "\n", encoding="utf-8")
print("\n".join(report))
if errors:
    raise SystemExit(1)
