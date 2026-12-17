"""Build the checked-in Austin synthetic dataset."""

import json
from collections import defaultdict
from pathlib import Path

from shapely import orient_polygons, union_all
from shapely.geometry import mapping, shape


DATA_DIR = Path(__file__).resolve().parent
RAW_PATH = DATA_DIR / "raw" / "austin-demo.json"
OUTPUT_PATH = DATA_DIR / "generated" / "austin-demo.json"
RECORD_FIELDS = {"id", "geometry", "sources"}


def polygon_geometry(record):
    geometry = shape(record["geometry"])
    if (
        geometry.geom_type not in {"Polygon", "MultiPolygon"}
        or geometry.is_empty
        or not geometry.is_valid
    ):
        raise ValueError(f"Invalid polygon geometry for {record.get('id', 'coverage')}")
    return geometry


def connected_components(pieces):
    """Collect groups joined by an intersection, including shared edges."""
    remaining = list(pieces)
    while remaining:
        component = [remaining.pop(0)]
        for _, geometry in component:
            touching = [piece for piece in remaining if geometry.intersects(piece[1])]
            component.extend(touching)
            for piece in touching:
                remaining.remove(piece)
        yield component


def merge_component(component):
    records = [record for record, _ in component]
    merged = min(records, key=lambda record: record["id"]).copy()
    union = union_all([geometry for _, geometry in component])
    merged["geometry"] = mapping(orient_polygons(union.normalize()))

    sources = {}
    for record in records:
        for source in record["sources"]:
            source_id = source["id"]
            if sources.setdefault(source_id, source) != source:
                raise ValueError(f"Conflicting source reference for {source_id}")
    merged["sources"] = [sources[source_id] for source_id in sorted(sources)]
    return merged


def normalize(raw):
    coverage = raw["coverage"]
    polygon_geometry(coverage)
    groups = defaultdict(list)
    for record in raw["restrictions"]:
        rule = {key: value for key, value in record.items() if key not in RECORD_FIELDS}
        altitude_limit = rule.pop("maxAltitudeFtAgl")
        signature = (altitude_limit, json.dumps(rule, sort_keys=True))
        groups[signature].append((record, polygon_geometry(record)))

    restrictions = [
        merge_component(component)
        for group in groups.values()
        for component in connected_components(group)
    ]
    restrictions.sort(key=lambda rule: rule["id"])
    return {"coverage": coverage, "restrictions": restrictions}


def build():
    raw = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    normalized = json.dumps(normalize(raw), indent=2) + "\n"
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(normalized, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    build()
