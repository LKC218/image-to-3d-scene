"""Build a file-only WebGL 2 review from Blender or a small indexed JSON mesh."""
import argparse
from base64 import b64encode
import json
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from viewer_audit import arguments, compare, read_page, scene_source

TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "viewer.html"


def pack(source, tolerance=1e-6, min_area=0.0):
    def encode(values, dtype):
        return b64encode(values.astype(dtype, copy=False).tobytes()).decode("ascii")

    page = dict(source=source["source"], cameras=source["cameras"], meshes=[], shots=[])
    for row in source["meshes"]:
        page["meshes"].append(dict(name=row["name"], color=row["color"], matrix=row["matrix"],
                                   vertices=encode(row["vertices"], "<f4"),
                                   triangles=encode(row["triangles"], "<u4")))
    report = compare(source, page, tolerance=tolerance, min_area=min_area)
    if report["issues"]:
        raise ValueError(f"encoded mesh failed verification: {report['issues'][:8]}")
    return page


def attach(page, manifest, candidate):
    from audit_common import read
    from comparison_page import build, index
    book = build(manifest, candidate)
    shots = index(read(manifest))
    identity = ("blend_sha256", "scene", "view_layer")
    if not page["cameras"] or not any(
            all(page["source"].get(k) and s.get(k) == page["source"][k] for k in identity)
            for s in book["sources"]):
        raise ValueError("attach shots from the exported scene and its cameras")
    for shot in book["shots"]:
        view = page["cameras"].get(shot["camera"])
        if (not view or shot["frame"] != page["source"]["frame"]
                or view["signature"] != shots[shot["camera"], shot["frame"]]["signature"]):
            raise ValueError(f"camera, frame or projection mismatch: {shot['camera']}")
    page["shots"] = book["shots"]
    page["shot_sources"] = book["sources"]


def render(page):
    data = json.dumps(page, ensure_ascii=False, allow_nan=False, separators=(",", ":")).replace("<", "\\u003c")
    return TEMPLATE.read_text(encoding="utf-8").replace("__MESH_DATA__", data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="config or previous viewer for --shots")
    parser.add_argument("output", type=Path)
    parser.add_argument("--tolerance", type=float, default=1e-6)
    parser.add_argument("--min-area", type=float, default=0.0)
    parser.add_argument("--shots", type=Path, help="render_probe manifest to embed using regular Python")
    parser.add_argument("--candidate", type=Path, help="second render_probe manifest for version comparison")
    args = parser.parse_args(arguments())
    try:
        if args.output.exists() or args.output.suffix.lower() != ".html":
            raise ValueError("supply a new .html path")
        if args.shots:
            page = read_page(args.input)
            attach(page, args.shots, args.candidate)
        elif args.candidate:
            raise ValueError("supply --shots for version comparison")
        else:
            page = pack(scene_source(args.input), args.tolerance, args.min_area)
        html = render(page)
        with args.output.open("x", encoding="utf-8", newline="\n") as out:
            out.write(html)
        print(args.output, len(page["meshes"]), "meshes,", len(page["shots"]), "shot pairs")
    except (OSError, ValueError, KeyError, OverflowError, TypeError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
