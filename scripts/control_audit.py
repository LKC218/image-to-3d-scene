"""Probe one rigid object control at a time, checking evaluated followers and restoration."""
import math
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from audit_common import blender_main, fields
from level_scene import finite, vector


def validate(cfg):
    fields(cfg, ("frame", "controls", "tolerance", "restore_tolerance"), ("controls",))
    if not isinstance(cfg["controls"], dict) or not cfg["controls"]:
        raise ValueError("expected named controls")
    tolerance = cfg.get("tolerance", 3e-5)
    restore = cfg.get("restore_tolerance", 1e-6)
    if not finite(tolerance) or tolerance < 0 or not finite(restore) or restore < 0:
        raise ValueError("expected nonnegative tolerances")
    for name, spec in cfg["controls"].items():
        fields(spec, ("translate", "yaw_deg", "members"))
        delta = spec.get("translate", [0, 0, 0])
        yaw = spec.get("yaw_deg", 0)
        if not name.strip() or not vector(delta, 3) or not finite(yaw) or not -180 <= yaw <= 180:
            raise ValueError(f"{name}: expected world XYZ translation and yaw in [-180,180]")
        if max(*map(abs, delta), abs(math.sin(math.radians(yaw))), 1 - math.cos(math.radians(yaw))) <= tolerance:
            raise ValueError(f"{name}: probe must exceed tolerance")
        if "members" in spec:
            members = spec["members"]
            if (not isinstance(members, list) or not members or name in members
                    or not all(isinstance(v, str) and v.strip() for v in members)
                    or len(set(members)) != len(members)):
                raise ValueError(f"{name}: expected distinct descendant names")
    return tolerance, restore


def max_delta(a, b):
    delta = [abs(x - y) for row_a, row_b in zip(a, b) for x, y in zip(row_a, row_b)]
    if not all(map(math.isfinite, delta)):
        raise ValueError("nonfinite transform")
    return max(delta)


def snapshot(ctx, objects):
    ctx.view_layer.update()
    graph = ctx.evaluated_depsgraph_get()
    return {n: obj.evaluated_get(graph).matrix_world.copy() for n, obj in objects.items()}


def probe(ctx, objects, initial, name, spec, descendants, tolerance, restore):
    from mathutils import Matrix, Vector
    root = objects[name]
    pivot = initial[name].translation
    translation = Vector(spec.get("translate", (0, 0, 0)))
    rotation = Matrix.Rotation(math.radians(spec.get("yaw_deg", 0)), 4, "Z")
    motion = Matrix.Translation(pivot + translation) @ rotation @ Matrix.Translation(-pivot)
    affected = descendants | {name}
    expected = {k: motion @ initial[k] for k in affected}
    if max_delta(expected[name], initial[name]) <= tolerance:
        raise ValueError(f"{name}: motion below tolerance at this scale")
    # Restoring matrix_basis alone can re-decompose the rotation or lose a negative scale.
    rotation_key = {"QUATERNION": "rotation_quaternion", "AXIS_ANGLE": "rotation_axis_angle"}.get(
        root.rotation_mode, "rotation_euler")
    saved = {key: tuple(getattr(root, key)) for key in ("location", rotation_key, "scale")}
    try:
        root.matrix_world = expected[name]
        pose = snapshot(ctx, objects)
    finally:
        for key, value in saved.items():
            setattr(root, key, value)
        reset = snapshot(ctx, objects)

    issues = []

    def compare(names, actual, target, limit, kind):
        maximum = 0.0
        for key in sorted(names):
            error = max_delta(actual[key], target[key])
            maximum = max(maximum, error)
            if error > limit:
                issues.append(dict(control=name, kind=kind, object=key, error=error))
        return maximum

    row = dict(descendants=len(descendants), translate=list(translation), yaw_deg=spec.get("yaw_deg", 0),
               matrix_max_delta=compare(affected, pose, expected, tolerance, "missed_motion"),
               unrelated_max_delta=compare(objects.keys() - affected, pose, initial, restore, "unrelated_motion"),
               restore_max_delta=compare(objects, reset, initial, restore, "restore_failed"))
    if "members" in spec:
        required = set(spec["members"])
        if required != descendants:
            issues.append(dict(control=name, kind="membership", missing=sorted(required - descendants),
                               unexpected=sorted(descendants - required)))
    return row, issues


def inspect(bpy, cfg, output):
    tolerance, restore = validate(cfg)
    ctx = bpy.context
    frame = cfg.get("frame", ctx.scene.frame_current)
    if type(frame) is not int:
        raise ValueError("frame must be an integer")
    ctx.scene.frame_set(frame)
    if ctx.scene.frame_current != frame:
        raise ValueError("frame out of range")
    objects = {o.name: o for o in ctx.view_layer.objects}
    if len(objects) != len(ctx.view_layer.objects):
        raise ValueError("ambiguous object names across libraries")
    descendants = {}
    for name in cfg["controls"]:
        root = objects[name]
        children = root.children_recursive
        if not children or any(objects.get(o.name) != o for o in children) or root.library:
            raise ValueError(f"{name}: expected a local control with descendants in the active layer")
        descendants[name] = {o.name for o in children}
    initial = snapshot(ctx, objects)
    controls, issues = {}, []
    for name, spec in cfg["controls"].items():
        row, problems = probe(ctx, objects, initial, name, spec, descendants[name], tolerance, restore)
        controls[name] = row
        issues.extend(problems)
        if row["restore_max_delta"] > restore:
            break  # The original baseline no longer holds. Do not contaminate another test.
    return dict(frame=frame, scale_length=ctx.scene.unit_settings.scale_length, objects=len(objects),
                tolerance=tolerance, restore_tolerance=restore, controls=controls,
                untested=sorted(cfg["controls"].keys() - controls.keys()), issues=issues)


if __name__ == "__main__":
    blender_main("control_audit", inspect)
