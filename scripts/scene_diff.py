"""Snapshot Blender structure for a lookdev pass, then compare two saved snapshots."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_common import blender_main, fields, read, write_new
from level_scene import finite

SCHEMA = "scene-structure/1"
LENS = ("type", "lens", "sensor_fit", "sensor_width", "sensor_height", "shift_x", "shift_y",
        "ortho_scale", "clip_start", "clip_end")
FRAME = ("resolution_x", "resolution_y", "resolution_percentage", "pixel_aspect_x",
         "pixel_aspect_y", "use_border", "use_crop_to_border",
         "border_min_x", "border_min_y", "border_max_x", "border_max_y")


def mesh_signature(mesh):
    """Include loose edges and polygon boundaries as well as the evaluated triangles."""
    import numpy as np
    digest = sha256()
    for seq, attr, width, dtype in (
        (mesh.vertices, "co", 3, "<f4"),
        (mesh.edges, "vertices", 2, "<i4"),
        (mesh.loops, "vertex_index", 1, "<i4"),
        (mesh.polygons, "loop_start", 1, "<i4"),
        (mesh.loop_triangles, "vertices", 3, "<i4"),
    ):
        values = np.empty(len(seq) * width, dtype=dtype)
        if len(seq):
            seq.foreach_get(attr, values)
        if attr == "co" and not np.isfinite(values).all():
            raise ValueError(f"nonfinite vertex in {mesh.name}")
        digest.update(len(seq).to_bytes(8, "little"))
        digest.update(values)
    return dict(vertices=len(mesh.vertices), triangles=len(mesh.loop_triangles), sha256=digest.hexdigest())


def snapshot(bpy, cfg, output):
    fields(cfg, ("frame",))
    scene = bpy.context.scene
    frame = cfg.get("frame", scene.frame_current)
    if type(frame) is not int:
        raise ValueError("frame must be an integer")
    scene.frame_set(frame)
    if scene.frame_current != frame:
        raise ValueError("frame outside Blender range")
    graph = bpy.context.evaluated_depsgraph_get()
    objects = {}
    mesh_cache = {}
    for ob in bpy.context.view_layer.objects:
        ev = ob.evaluated_get(graph)
        name = ob.name_full
        if name in objects:
            raise ValueError(f"ambiguous object name {name}")
        row = dict(type=ob.type, parent=ob.parent.name_full if ob.parent else None,
                   collections=sorted(c.name_full for c in ob.users_collection),
                   matrix=[v for axis in ev.matrix_world for v in axis],
                   hide_render=ev.hide_render)
        if ob.type == "MESH":
            key = ev.data.as_pointer()
            if key not in mesh_cache:
                mesh_cache[key] = mesh_signature(ev.data)
            row["mesh"] = mesh_cache[key]
        elif ob.type == "CAMERA":
            row["projection"] = {key: getattr(ev.data, key) for key in LENS}
        objects[name] = row
    if not objects:
        raise ValueError("empty view layer")
    settings = dict(frame=frame, scale_length=scene.unit_settings.scale_length,
                    camera=scene.camera.name_full if scene.camera else None,
                    render={k: getattr(scene.render, k) for k in FRAME})
    return dict(schema=SCHEMA, settings=settings, objects=objects, issues=[])


def valid_name(value):
    return isinstance(value, str) and bool(value.strip())


def validate(data):
    keys = ("source", "schema", "objects", "settings", "issues")
    fields(data, keys, keys)
    if data["schema"] != SCHEMA or data["issues"] != []:
        raise ValueError("expected a clean scene_diff snapshot")
    src = data["source"]
    if (not isinstance(src, dict) or not all(isinstance(src.get(k), str) and src[k] for k in
            ("scene", "view_layer", "blend", "blender")) or
            not re.fullmatch("[0-9a-f]{64}", str(src.get("blend_sha256")))):
        raise ValueError("missing source identity")
    keys = ("frame", "scale_length", "camera", "render")
    fields(data["settings"], keys, keys)
    fields(data["settings"]["render"], FRAME, FRAME)
    if type(data["settings"]["frame"]) is not int:
        raise ValueError("invalid snapshot frame")
    settings = data["settings"]
    render = settings["render"]
    if (not finite(settings["scale_length"]) or settings["scale_length"] <= 0
            or (settings["camera"] is not None and not valid_name(settings["camera"]))
            or not all(type(render[k]) is int and render[k] > 0 for k in FRAME[:3])
            or not all(finite(render[k]) and render[k] > 0 for k in FRAME[3:5])
            or not all(type(render[k]) is bool for k in FRAME[5:7])
            or not all(finite(render[k]) and 0 <= render[k] <= 1 for k in FRAME[7:])):
        raise ValueError("invalid units, camera name or render dimensions")
    if not isinstance(data["objects"], dict) or not data["objects"]:
        raise ValueError("missing objects")
    for name, row in data["objects"].items():
        keys = ("type", "parent", "collections", "matrix", "hide_render")
        fields(row, (*keys, "mesh", "projection"), keys)
        if (not valid_name(name) or not valid_name(row["type"])
                or type(row["hide_render"]) is not bool
                or (row["parent"] is not None and not valid_name(row["parent"]))
                or not isinstance(row["collections"], list)
                or not all(map(valid_name, row["collections"]))
                or ("mesh" in row) != (row["type"] == "MESH")
                or ("projection" in row) != (row["type"] == "CAMERA")):
            raise ValueError(f"inconsistent object type for {name}")
        if (not isinstance(row["matrix"], list) or len(row["matrix"]) != 16
                or not all(map(finite, row["matrix"]))):
            raise ValueError(f"invalid transform of {name}")
        if row["type"] == "MESH":
            mesh = row.get("mesh")
            fields(mesh, ("sha256", "vertices", "triangles"), ("sha256", "vertices", "triangles"))
            if (not re.fullmatch("[0-9a-f]{64}", str(mesh.get("sha256")))
                    or any(type(mesh[k]) is not int or mesh[k] < 0 for k in ("vertices", "triangles"))):
                raise ValueError(f"missing mesh signature of {name}")
        if row["type"] == "CAMERA":
            lens = row.get("projection")
            fields(lens, LENS, LENS)
            if (not valid_name(lens["type"]) or not valid_name(lens["sensor_fit"])
                    or not all(finite(lens[k]) for k in LENS if k not in ("type", "sensor_fit"))
                    or min(lens["lens"], lens["sensor_width"], lens["sensor_height"],
                           lens["ortho_scale"], lens["clip_start"], lens["clip_end"]) <= 0):
                raise ValueError(f"invalid projection of {name}")


def compare(before, after):
    for doc in (before, after):
        validate(doc)
    issues = []
    for group, keys in (("source", ("scene", "view_layer", "blender")),
                        ("settings", before["settings"])):
        for key in keys:
            if before[group][key] != after[group][key]:
                issues.append(dict(field=key, before=before[group][key], after=after[group][key]))
    left, right = before["objects"], after["objects"]
    for name in sorted(left.keys() | right.keys()):
        if name not in left or name not in right:
            issues.append(dict(object=name, change="added" if name in right else "removed"))
        else:
            changed = sorted(k for k in left[name].keys() | right[name].keys()
                             if left[name].get(k) != right[name].get(k))
            if changed:
                issues.append(dict(object=name, fields=changed))
    return dict(before=before["source"], after=after["source"], issues=issues,
                object_counts=[len(left), len(right)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("before", "after", "report"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    try:
        result = compare(read(args.before), read(args.after))
        write_new(args.report, result)
    except (ValueError, TypeError, OSError, OverflowError) as exc:
        parser.error(str(exc))
    print(args.report, len(result["issues"]), "differences")
    return int(bool(result["issues"]))


if __name__ == "__main__":
    if "bpy" in sys.modules:
        blender_main("scene_diff", snapshot)
    else:
        sys.exit(main())
