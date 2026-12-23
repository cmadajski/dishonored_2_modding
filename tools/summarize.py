"""Check the private JSONL catalog stream and summarize without exporting assets."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path


def normalize(name):
    return name.replace("\\", "/").casefold()


def entries(lines, catalogs):
    """Require exactly the expected catalog headers, including the empty fourth."""
    rows = map(json.loads, lines)
    for catalog, digest in catalogs.items():
        header = next(rows, {})
        if header.get("catalog") != catalog or header.get("sha256") != digest:
            raise ValueError(f"missing or wrong catalog: {catalog}")
        count = header["entries"]
        if count < 0:
            raise ValueError("negative entry count")
        for _ in range(count):
            row = next(rows, None)
            if not row or "catalog" in row:
                raise ValueError(f"truncated catalog: {catalog}")
            yield catalog, row
    if next(rows, None) is not None:
        raise ValueError("unexpected trailing rows")


def summarize(lines, catalogs):
    counts = {catalog: Counter() for catalog in catalogs}
    names = defaultdict(list)
    kinds, formats, unknown, review = Counter(), Counter(), Counter(), Counter()
    ids = defaultdict(lambda: defaultdict(set))
    maps, materials = [], []
    images, parts, expected = defaultdict(list), Counter(), Counter()
    for catalog, row in entries(lines, catalogs):
        kind, name, rid = row["kind"], row["name"], row["id"]
        count = counts[catalog]
        count["entries"] += 1
        kinds[kind] += 1
        ids[catalog][rid].add(kind)
        if name:
            names[kind, normalize(name)].append((catalog, name, row["sha256"]))
        else:
            count["unnamed"] += 1
        if "review" in row:
            review[kind] += 1
        data = row.get("details", {})
        if name.endswith(".mapresources") and "ids" in data:
            maps.append((catalog, name, set(data["ids"])))
        if kind == "material":
            count["materials"] += 1
            materials.append((catalog, row))
        if kind != "image" or not name:
            continue
        if name.endswith(".bimage7"):
            count["bases"] += 1
            if not data:
                continue
            images[catalog, normalize(name)].append(data["format"])
            if data["format"]:
                formats[data["format"]] += 1
            else:
                unknown[str(data["fields"])] += 1
            if data["streamed"]:
                count["split_bases"] += 1
            for level in range(data["streamed"]):
                expected[catalog, rid, f"{name}_mip{level}"] += 1
        else:
            count["parts"] += 1
            parts[catalog, rid, name] += 1

    # Count conflicting *keys*, not pairs or redundant copies. Don't merge them.
    duplicates, variants, conflicts, within = Counter(), Counter(), Counter(), Counter()
    for (kind, _), copies in names.items():
        if len(copies) > 1:
            duplicates[kind] += 1
            if len({catalog for catalog, _, _ in copies}) < len(copies):
                within[kind] += 1
            if len({spelling for _, spelling, _ in copies}) > 1:
                variants[kind] += 1
            if len({digest for _, _, digest in copies}) > 1:
                conflicts[kind] += 1

    pom, programs, heights_by_format = Counter(), Counter(), Counter()
    enabled = defaultdict(dict)
    unique_materials, unique_heights = set(), set()
    for catalog, row in materials:
        data = row.get("details", {})
        pom["token"] += row["parallax_token"]
        pom["height_token"] += row["height_token"]
        if data.get("parallax_option") != "1":
            continue
        pom["option_1"] += 1
        heights = [src for slot, src in data["slots"] if slot.casefold() == "heightmap" and src]
        if len(heights) != 1:
            continue
        height = normalize(heights[0])
        formats_for_path = images.get((catalog, height), [])
        if len(formats_for_path) == 1:
            pom["same_catalog_height"] += 1
            heights_by_format[formats_for_path[0] or "unknown"] += 1
            program = (data["program"] or "unknown").casefold()
            enabled[catalog][row["id"]] = program
            programs[program] += 1
            unique_materials.add(normalize(row["name"]))
            unique_heights.add(height)
    pom["unique_bound_material_paths"] = len(unique_materials)
    pom["unique_height_paths"] = len(unique_heights)

    routes = []
    for catalog, name, refs in maps:
        kinds_by_id = ids[catalog]
        routes.append({
            "name": name, "catalog": catalog, "ids": len(refs),
            "unresolved_ids": sorted(refs - kinds_by_id.keys()),
            "images": sum("image" in kinds_by_id.get(i, ()) for i in refs),
            "materials": sum("material" in kinds_by_id.get(i, ()) for i in refs),
            "parallax_programs": Counter(enabled[catalog][i] for i in refs & enabled[catalog].keys()),
        })
    return {
        "entries": kinds.total(), "kinds": kinds, "catalogs": counts,
        "formats": formats, "unknown_format_fields": unknown, "parse_review": review,
        "missing_parts": (expected - parts).total(), "extra_parts": (parts - expected).total(),
        "duplicate_keys": duplicates, "duplicates_within_catalog": within,
        "case_or_separator_variants": variants, "different_payloads": conflicts,
        "unique_bases": len({path for _, path in images}),
        "unique_materials": len({normalize(r["name"]) for _, r in materials}),
        "parallax": pom, "parallax_programs_with_height": programs,
        "height_formats": heights_by_format, "maps": routes,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="directory containing baseline.json and entries.jsonl")
    args = parser.parse_args()
    baseline = json.loads((args.run / "baseline.json").read_text())
    if baseline["build"] != "17576867" or baseline["scratch_restore"] != "pass":
        raise ValueError("expected a verified backup of build 17576867")
    files = baseline["files"]["game"]
    catalogs = {f"game{i}_patch.index": files[f"base/game{i}_patch.index"]["sha256"] for i in range(1, 5)}
    with (args.run / "entries.jsonl").open() as lines:
        report = summarize(lines, catalogs)
    print(json.dumps({"build": baseline["build"], **report}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
