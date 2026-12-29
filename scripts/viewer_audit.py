"""Compare corresponding triangle corners or read the offline viewer's actual buffers."""
import argparse
import base64
import json
from pathlib import Path
import sys

import numpy as np

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_common import digest, fields, read, write_new
from level_scene import finite, unique


def numbers(values, shape):
    values = np.asarray(values)
    if (values.ndim != len(shape) + 1 or values.shape[1:] != shape or values.dtype.kind not in "iuf"
            or not np.isfinite(values).all()):
        raise ValueError(f"expected finite numeric array with shape (n, {shape})")
    return values


def audit_triangles(source, decoded, *, tolerance=1e-6, min_area=0.0):
    """Both arrays have shape (n,3,3), same frame, basis, units, face and corner order."""
    if not all(finite(x) and x >= 0 for x in (tolerance, min_area)):
        raise ValueError("tolerance and min_area must be finite and nonnegative")
    src = numbers(source, (3, 3)).astype(np.float64, copy=False)
    dst = numbers(decoded, (3, 3)).astype(np.float64, copy=False)
    if not len(src):
        raise ValueError("empty source")
    result = dict(source_triangles=len(src), decoded_triangles=len(dst), max_axis_error=None,
                  tolerance=tolerance, min_area=min_area, counts={}, samples={}, issues=[])
    if len(src) != len(dst):
        result["issues"].append("triangle_count")
        return result  # One omitted face can shift every subsequent pair.

    def area_vectors(p):
        return np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])

    def record(key, mask):
        indices = np.flatnonzero(mask)
        result["counts"][key] = len(indices)
        if len(indices):
            result["issues"].append(key)
            result["samples"][key] = indices[:8].tolist()

    a, b = area_vectors(src), area_vectors(dst)
    sa, sb = np.linalg.norm(a, axis=1) / 2, np.linalg.norm(b, axis=1) / 2
    dot = np.einsum("ij,ij->i", a, b)
    error = np.max(np.abs(src - dst), axis=(1, 2))
    if not all(np.isfinite(x).all() for x in (sa, sb, dot, error)):
        raise ValueError("triangle calculations overflowed")
    result["max_axis_error"] = float(error.max())
    result["worst_triangle"] = int(error.argmax())
    record("source_degenerate", sa <= min_area)
    record("degenerate", sb <= min_area)
    record("flipped", (dot <= 0) & (sa > min_area) & (sb > min_area))
    record("position", error > tolerance)
    return result


def mesh(name, vertices, triangles, color, matrix=None):
    vertices = numbers(vertices, (3,))
    triangles = numbers(triangles, (3,))
    if (not isinstance(name, str) or not name.strip() or not len(triangles)
            or triangles.dtype.kind not in "iu" or triangles.min() < 0 or triangles.max() >= len(vertices)):
        raise ValueError(f"invalid name or triangle indices in {name!r}")
    if not isinstance(color, list) or len(color) != 3 or not all(finite(x) and 0 <= x <= 1 for x in color):
        raise ValueError(f"expected RGB in [0,1] for {name!r}")
    transform = np.eye(4) if matrix is None else numbers(matrix, (4,))
    if transform.shape != (4, 4) or not np.array_equal(transform[3], [0, 0, 0, 1]):
        raise ValueError(f"expected affine matrix for {name!r}")
    return dict(name=name, vertices=vertices, triangles=triangles, color=color, matrix=transform.tolist())


def world_triangles(row):
    # Adding the translation in float32 first can erase sub-micron bevels.
    transform = np.asarray(row["matrix"], dtype=np.float64)
    world = row["vertices"] @ transform[:3, :3].T + transform[:3, 3]
    return world[row["triangles"]]


def scene_source(path):
    """Read either a JSON fixture or selected evaluated Blender objects, one static frame."""
    cfg = read(path)
    if "bpy" not in sys.modules:
        fields(cfg, ("meshes",), ("meshes",))
        rows = cfg["meshes"]
        for row in rows:
            fields(row, ("name", "vertices", "triangles", "color", "matrix"), ("name", "vertices", "triangles"))
        return dict(source={"json_sha256": digest(path)}, cameras={}, meshes=[
            mesh(r["name"], r["vertices"], r["triangles"], r.get("color", [.45, .52, .61]),
                 r.get("matrix")) for r in rows])

    import bpy
    if not bpy.app.background or not bpy.data.filepath:
        raise ValueError("use background mode with a saved .blend")
    fields(cfg, ("frame", "objects", "cameras", "blend_sha256"))
    scene, layer = bpy.context.scene, bpy.context.view_layer
    blend = Path(bpy.data.filepath)
    sha = digest(blend)
    if cfg.get("blend_sha256", sha) != sha:
        raise ValueError("wrong blend_sha256")
    frame = cfg.get("frame", scene.frame_current)
    if type(frame) is not int:
        raise ValueError("frame must be an integer")
    scene.frame_set(frame)
    if scene.frame_current != frame:
        raise ValueError("frame out of range")
    graph = bpy.context.evaluated_depsgraph_get()
    meta = dict(blend=blend.name, blend_sha256=sha, scene=scene.name, frame=frame,
                view_layer=layer.name, scale_length=scene.unit_settings.scale_length)
    selected = cfg.get("objects", [o.name for o in layer.objects if o.type == "MESH" and o.visible_get()])
    cameras = cfg.get("cameras", [])
    for names in (selected, cameras):
        if (not isinstance(names, list) or not all(isinstance(n, str) and n for n in names)
                or len(set(names)) != len(names)):
            raise ValueError("supply unique object and camera names")
    # Blender permits identical names in different libraries. A second lookup by
    # name could silently replace a visible mesh by its hidden namesake.
    wanted = set(selected) | set(cameras)
    objects = {}
    for obj in layer.objects:
        if obj.name in wanted:
            if obj.name in objects:
                raise ValueError(f"ambiguous object name in view layer: {obj.name}")
            objects[obj.name] = obj
    views = {}
    r = scene.render
    for name in cameras:
        obj = objects[name].evaluated_get(graph)
        if obj.type != "CAMERA" or obj.data.type not in ("PERSP", "ORTHO"):
            raise ValueError(f"expected a perspective or orthographic camera: {name}")
        matrix = np.array(obj.matrix_world)
        projection = np.array(obj.calc_matrix_camera(graph, x=r.resolution_x, y=r.resolution_y,
                              scale_x=r.pixel_aspect_x, scale_y=r.pixel_aspect_y))
        rigid = np.array(obj.matrix_world.normalized(), dtype=np.float64)
        if not np.allclose(rigid[:3, :3].T @ rigid[:3, :3], np.eye(3), atol=1e-5) or np.linalg.det(rigid) <= 0:
            raise ValueError(f"camera has shear or reflection: {name}")
        views[name] = dict(signature=dict(matrix=matrix.tolist(), type=obj.data.type, projection=projection.tolist()),
                           aspect=r.resolution_x * r.pixel_aspect_x / (r.resolution_y * r.pixel_aspect_y),
                           clip=(projection @ np.linalg.inv(rigid)).T.ravel().tolist())
    rows = []
    for name in selected:
        obj = objects[name].evaluated_get(graph)
        if obj.type != "MESH":
            raise ValueError(f"expected mesh: {name}")
        data = obj.data
        points = np.empty((len(data.vertices), 3), dtype="f")
        indices = np.empty((len(data.loop_triangles), 3), dtype="i")
        data.vertices.foreach_get("co", points.ravel())
        data.loop_triangles.foreach_get("vertices", indices.ravel())
        matrix = np.asarray(obj.matrix_world, dtype=np.float64)
        mat = obj.active_material
        color = list(mat.diffuse_color[:3] if mat else obj.color[:3])
        rows.append(mesh(name, points, indices, [min(1., max(0., x)) for x in color], matrix))
    return dict(source=meta, cameras=views, meshes=rows)


BLOCK = '<script type="application/json" id="mesh-data">'


def read_page(path):
    html = path.read_text(encoding="utf-8")
    if html.count(BLOCK) != 1 or not html.rstrip().endswith("</html>"):
        raise ValueError("expected one complete static viewer page")
    block, end, _ = html.split(BLOCK)[1].partition("</script>")
    if not end:
        raise ValueError("incomplete payload")
    return json.loads(block, object_pairs_hook=unique)


def decoded(row):
    def array(key, dtype):
        blob = base64.b64decode(row[key], validate=True)
        return np.frombuffer(blob, dtype=dtype).reshape(-1, 3)
    return mesh(row["name"], array("vertices", "<f4"), array("triangles", "<u4"), row["color"], row["matrix"])


def index(rows):
    by_name = {row["name"]: row for row in rows}
    if not by_name or len(by_name) != len(rows):
        raise ValueError("expected nonempty meshes with unique names")
    return by_name


def compare(original, page, **limits):
    expected, actual = index(original["meshes"]), index(page["meshes"])
    issues, reports = [], {}
    for key in ("source", "cameras"):
        if original[key] != page[key]:
            issues.append([key, "mismatch"])
    for name in sorted(expected.keys() | actual.keys()):
        if name not in expected or name not in actual:
            issues.append([name, "missing" if name not in actual else "unexpected"])
            continue
        a, b = expected[name], decoded(actual[name])
        report = audit_triangles(world_triangles(a), world_triangles(b), **limits)
        reports[name] = report
        issues.extend([name, problem] for problem in report["issues"])
    return dict(source=original["source"], meshes=reports, issues=issues)


def arguments():
    if "bpy" in sys.modules:
        return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return sys.argv[1:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("page", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("--tolerance", type=float, default=1e-6)
    parser.add_argument("--min-area", type=float, default=0.0)
    args = parser.parse_args(arguments())
    try:
        result = compare(scene_source(args.config), read_page(args.page),
                         tolerance=args.tolerance, min_area=args.min_area)
        result["page_sha256"] = digest(args.page)
        write_new(args.report, result)
        print(args.report, "REVIEW" if result["issues"] else "OK")
        return int(bool(result["issues"]))
    except (OSError, ValueError, TypeError, KeyError, OverflowError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    if (status := main()):
        raise SystemExit(status)
