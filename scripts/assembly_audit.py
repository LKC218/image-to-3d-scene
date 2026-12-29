"""Trace evaluated triangle islands to an anchor through direct surface contacts."""
from collections import defaultdict
from pathlib import Path
import sys
from typing import NamedTuple

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from audit_common import blender_main, fields
from contact_audit import mesh_data, parts
from level_scene import expand_groups, finite


class Island(NamedTuple):
    key: tuple
    low: tuple
    high: tuple
    tree: object


def validate(cfg, available):
    fields(cfg, ("frame", "groups", "target", "anchor", "anchor_island", "exclude",
                 "required_contacts", "forbidden_contacts", "epsilon", "mirrors", "mounts"),
           ("groups", "target", "anchor", "epsilon"))
    epsilon = cfg["epsilon"]
    index = cfg.get("anchor_island", 0)
    if not finite(epsilon) or epsilon < 0 or type(index) is not int or index < 0:
        raise ValueError("expected nonnegative epsilon and integer anchor_island")
    groups = {k: set(names) for k, names in expand_groups(cfg["groups"], available).items()}
    selected = groups[cfg["target"]].copy()
    if "exclude" in cfg:
        if not groups[cfg["exclude"]] <= selected:
            raise ValueError("exclude must be a subset of target")
        selected -= groups[cfg["exclude"]]
    if cfg["anchor"] not in selected:
        raise ValueError("anchor must name a mesh in the remaining selection")

    def pair(names):
        if not isinstance(names, list) or len(names) != 2 or not all(isinstance(n, str) for n in names):
            raise ValueError("expected a pair of group names")
        a, b = (groups[n] for n in names)
        if a & b or not (a | b) <= selected:
            raise ValueError("both groups must be disjoint subsets of selected meshes")

    seen = set()
    for key in ("required_contacts", "forbidden_contacts"):
        checks = cfg.get(key, [])
        if not isinstance(checks, list):
            raise ValueError(f"expected a list for {key}")
        for names in checks:
            pair(names)
            if frozenset(names) in seen:
                raise ValueError("duplicate or conflicting contact rule")
            seen.add(frozenset(names))
    mounts = cfg.get("mounts", {})
    if not isinstance(mounts, dict):
        raise ValueError("mounts must map mesh names to their direct supports")
    for part, supports in mounts.items():
        if (part not in selected or not isinstance(supports, list) or not supports
                or not all(isinstance(s, str) and s in selected and s != part for s in supports)
                or len(set(supports)) != len(supports)):
            raise ValueError(f"invalid direct supports for {part!r}")
    mirrors = cfg.get("mirrors", [])
    if not isinstance(mirrors, list):
        raise ValueError("expected a list of mirror tests")
    for spec in mirrors:
        fields(spec, ("groups", "axis", "offset", "tolerance"), ("groups", "axis", "tolerance"))
        pair(spec["groups"])
        if (spec["axis"] not in ("X", "Y", "Z") or not finite(spec.get("offset", 0))
                or not finite(spec["tolerance"]) or spec["tolerance"] < 0):
            raise ValueError("invalid mirror plane or tolerance")
    return selected, groups


def geometry(ob, epsilon):
    from mathutils.bvhtree import BVHTree
    points, triangles = mesh_data(ob)
    islands = []
    for i, (indices, faces) in enumerate(parts(triangles)):
        remap = {v: j for j, v in enumerate(indices)}
        xyz = [points[v] for v in indices]
        local = [[remap[v] for v in t] for t in faces]
        tree = BVHTree.FromPolygons(xyz, local, all_triangles=True, epsilon=epsilon)
        islands.append(Island((ob.name, i), tuple(map(min, zip(*xyz))), tuple(map(max, zip(*xyz))), tree))
    return points, islands


def contacts(islands, padding):
    """Sweep on world X, including pairs of distinct islands of one object."""
    active = []
    for b in sorted(islands, key=lambda item: item.low[0]):
        active = [a for a in active if a.high[0] + padding >= b.low[0]]
        for a in active:
            if any(a.low[i] > b.high[i] + padding or b.low[i] > a.high[i] + padding for i in (1, 2)):
                continue
            if a.tree.overlap(b.tree):
                yield tuple(sorted((a.key, b.key)))
        active.append(b)


def network(keys, edges, anchor, groups, cfg):
    if anchor not in keys:
        raise ValueError("anchor island not found")
    adjacent, linked = defaultdict(set), defaultdict(set)
    for a, b in edges:
        adjacent[a].add(b)
        adjacent[b].add(a)
        linked[a[0]].add(b[0])
        linked[b[0]].add(a[0])
    visited, queue = {anchor}, [anchor]
    while queue:
        new = adjacent[queue.pop()] - visited
        queue.extend(new)
        visited.update(new)
    isolated = sorted(keys - visited)
    issues = [dict(kind="isolated", island=k) for k in isolated]
    for key in ("required_contacts", "forbidden_contacts"):
        for left, right in cfg.get(key, []):
            pairs = sorted((a, b) for a in groups[left] for b in linked[a] & groups[right])
            if bool(pairs) != (key == "required_contacts"):
                issues.append(dict(kind="forbidden_contact" if pairs else "missing_contact",
                                   groups=[left, right], pairs=pairs))
    mounts = cfg.get("mounts", {})
    if mounts:
        # Check each island against its own supports. A path through a sibling
        # can make a misplaced fastener reachable without seating it.
        expected = {tuple(sorted((part, host))) for part, hosts in mounts.items() for host in hosts}
        for key in sorted(keys):
            if key[0] in mounts:
                missing = sorted(set(mounts[key[0]]) - {other[0] for other in adjacent[key]})
                if missing:
                    issues.append(dict(kind="missing_mount", island=key, supports=missing))
        for a, b in edges:
            if a[0] == b[0] or (a[0] not in mounts and b[0] not in mounts):
                continue
            if tuple(sorted((a[0], b[0]))) not in expected:
                issues.append(dict(kind="unexpected_contact", islands=[a, b]))
    return isolated, issues


def mirror(spec, groups, points):
    from mathutils.kdtree import KDTree
    axis = "XYZ".index(spec["axis"])
    left, right = ([list(p) for name in sorted(groups[key]) for p in points[name]] for key in spec["groups"])
    for p in left:
        p[axis] = 2 * spec.get("offset", 0) - p[axis]

    def worst(src, dst):
        tree = KDTree(len(dst))
        for i, p in enumerate(dst):
            tree.insert(p, i)
        tree.balance()
        return max(tree.find(p)[2] for p in src)

    delta = max(worst(left, right), worst(right, left))
    return dict(**spec, vertices=[len(left), len(right)], max_distance=delta,
                passed=len(left) == len(right) and delta <= spec["tolerance"])


def inspect(bpy, cfg, output):
    ctx = bpy.context
    frame = cfg.get("frame", ctx.scene.frame_current)
    if type(frame) is not int:
        raise ValueError("frame must be an integer")
    ctx.scene.frame_set(frame)
    if ctx.scene.frame_current != frame:
        raise ValueError("frame out of range")
    graph = ctx.evaluated_depsgraph_get()
    visible = [o for o in ctx.view_layer.objects if o.type == "MESH" and o.visible_get()]
    available = {o.name: o for o in visible}
    if len(available) != len(visible):
        raise ValueError("ambiguous visible mesh names across libraries")
    selected, groups = validate(cfg, available)
    points, islands = {}, []
    mirror_names = {name for spec in cfg.get("mirrors", []) for k in spec["groups"] for name in groups[k]}
    for name in sorted(selected):
        xyz, pieces = geometry(available[name].evaluated_get(graph), cfg["epsilon"])
        if name in mirror_names:
            points[name] = xyz
        islands.extend(pieces)
    anchor = cfg["anchor"], cfg.get("anchor_island", 0)
    edges = sorted(contacts(islands, 2 * cfg["epsilon"]))
    isolated, issues = network({island.key for island in islands}, edges, anchor, groups, cfg)
    mirrors = [mirror(spec, groups, points) for spec in cfg.get("mirrors", [])]
    issues.extend(dict(kind="mirror", groups=row["groups"]) for row in mirrors if not row["passed"])
    return dict(frame=frame, graph=graph.mode, scale_length=ctx.scene.unit_settings.scale_length,
                meshes=len(selected), objects=sorted(selected),
                excluded=sorted(groups[cfg["exclude"]]) if "exclude" in cfg else [],
                mesh_islands=len(islands), anchor=anchor, epsilon=cfg["epsilon"], contacts=edges,
                isolated_islands=isolated, mirrors=mirrors, issues=issues)


if __name__ == "__main__":
    blender_main("assembly_audit", inspect)
