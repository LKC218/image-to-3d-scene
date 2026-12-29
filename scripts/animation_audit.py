"""Check a constant-rate edit plan against optional production measurements."""
import argparse
from fractions import Fraction
import math
from pathlib import Path

from audit_common import digest, fields, read, write_new
from level_scene import finite, vector


def interval(value, name):
    if not vector(value, 2) or any(type(x) is not int for x in value) or value[0] > value[1]:
        raise ValueError(f"{name}: expected inclusive integer frame range")
    return value


def frequency(value):
    if not (finite(value) or isinstance(value, str) and "/" in value):
        raise ValueError("expected positive fps or a ratio such as 30000/1001")
    try:
        rate = Fraction(str(value))
    except ZeroDivisionError as exc:
        raise ValueError("zero fps denominator") from exc
    if rate <= 0:
        raise ValueError("expected positive fps")
    return rate


def limits(spec, *keys):
    for key in keys:
        if key in spec and (not finite(spec[key]) or spec[key] < 0):
            raise ValueError(f"{key}: expected a finite nonnegative number")


def timeline(config, issues):
    first, last = interval(config["range"], "range")
    shots = config["shots"]
    if not isinstance(shots, dict) or not shots:
        raise ValueError("expected shots keyed by unique shot ID")
    edges = {first, last + 1}
    plates = 0
    for name, span in shots.items():
        a, b = interval(span, name)
        if not isinstance(name, str) or not name.strip() or a < first or b > last:
            raise ValueError(f"invalid shot ID or range: {name}")
        edges.update((a, b + 1))
        plates += b - a + 1

    def active(frame):
        return sorted(name for name, (a, b) in shots.items() if a <= frame <= b)

    overlaps = []
    edges = sorted(edges)
    for a, b in zip(edges, edges[1:]):
        layers = active(a)
        if not layers:
            issues.append(dict(code="gap", range=[a, b-1]))
        elif len(layers) > 1:
            overlaps.append(dict(range=[a, b-1], shots=layers))
    result = dict(frames=last - first + 1, plates=plates, overlaps=overlaps,
                  overlap_frames=sum(x["range"][1] - x["range"][0] + 1 for x in overlaps))
    if "frames" not in config:
        return result

    rows = config["frames"]
    if not isinstance(rows, list):
        raise ValueError("expected ordered frames")
    seen = set()
    previous = None
    total = 0
    for row in rows:
        fields(row, ("frame", "plates"), ("frame", "plates"))
        f, ids = row["frame"], row["plates"]
        if (type(f) is not int or not isinstance(ids, list)
                or not all(isinstance(key, str) and key.strip() for key in ids)):
            raise ValueError("expected integer frame and list of plate IDs")
        if not first <= f <= last:
            issues.append(dict(code="extra_frame", frame=f))
        elif f in seen or (previous is not None and f < previous):
            issues.append(dict(code="frame_order", frame=f, previous=previous))
        previous = f
        seen.add(f)
        total += len(ids)
        expected = active(f)
        if sorted(ids) != expected:
            issues.append(dict(code="plate_coverage", frame=f, expected=expected, actual=ids))
    valid = sorted(f for f in seen if first <= f <= last)
    for a, b in zip([first-1] + valid, valid + [last+1]):
        if b > a+1:
            issues.append(dict(code="missing_frames", range=[a+1, b-1]))
    result.update(measured_frames=len(rows), measured_plates=total)
    return result


def samples(spec, span, required, optional=()):
    rows = spec["samples"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("expected nonempty samples")
    previous = span[0] - 1
    for row in rows:
        fields(row, required + optional, required)
        f = row["frame"]
        if type(f) is not int or not previous < f <= span[1]:
            raise ValueError(f"out-of-order or out-of-range sample: {f}")
        previous = f
        yield f, row


def framing(spec, span, issues):
    keys = ("size", "reference_size", "max_error_reference_px", "min_margin_px", "samples")
    fields(spec, keys, keys)
    limits(spec, "max_error_reference_px", "min_margin_px")
    for size in (spec["size"], spec["reference_size"]):
        if not vector(size, 2) or any(type(n) is not int or n <= 0 for n in size):
            raise ValueError("expected two positive integer dimensions")
    w, h = spec["size"]
    rw, rh = spec["reference_size"]
    scale = (rw/w, rh/h) * 2
    result = dict(max_error_reference_px=-1, max_error_px=-1)
    for f, row in samples(spec, span, ("frame", "box", "bounds"), ("crop",)):
        box, bounds = row["box"], row["bounds"]
        crop = row.get("crop", [0, 0, w, h])
        for rect in (box, bounds, crop):
            if not vector(rect, 4) or rect[0] >= rect[2] or rect[1] >= rect[3]:
                raise ValueError(f"F{f}: expected [left, top, right, bottom] with positive area")
        if crop[0] < 0 or crop[1] < 0 or crop[2] > w or crop[3] > h:
            raise ValueError(f"F{f}: crop outside output")
        delta = [abs(a-b) for a, b in zip(box, bounds)]
        error = max(d*s for d, s in zip(delta, scale))
        margin = min(bounds[0]-crop[0], bounds[1]-crop[1], crop[2]-bounds[2], crop[3]-bounds[3])
        if not finite(error) or not finite(margin):
            raise ValueError(f"F{f}: measurements outside numeric range")
        result["max_error_px"] = max(result["max_error_px"], *delta)
        if error > result["max_error_reference_px"]:
            result.update(max_error_reference_px=error, error_frame=f)
        if margin < result.get("min_margin_px", math.inf):
            result.update(min_margin_px=margin, margin_frame=f)
        if error > spec["max_error_reference_px"]:
            issues.append(dict(code="framing_error", frame=f, error_reference_px=error))
        if margin < spec["min_margin_px"]:
            issues.append(dict(code="crop_margin", frame=f, margin_px=margin))
    result["samples"] = len(spec["samples"])
    return result


def motion(spec, shots, issues):
    fields(spec, ("shot", "samples", "min_span_px", "max_step_px"), ("shot", "samples"))
    limits(spec, "min_span_px", "max_step_px")
    shot = spec["shot"]
    if not isinstance(shot, str) or shot not in shots:
        raise ValueError(f"unknown shot: {shot}")
    points = []
    peak = -1
    for f, row in samples(spec, shots[shot], ("frame", "xy")):
        xy = row["xy"]
        if not vector(xy, 2) or (points and f != first + len(points)):
            raise ValueError(f"{shot} F{f}: expected consecutive finite screen points")
        if not points:
            first = f
        else:
            step = math.dist(points[-1], xy)
            if step > peak:
                peak, end = step, f
            if step > spec.get("max_step_px", math.inf):
                issues.append(dict(code="motion_step", shot=shot, frame=f, step_px=step))
        points.append(xy)
    if len(points) < 2:
        raise ValueError(f"{shot}: need at least two samples")
    span = math.hypot(*(max(axis)-min(axis) for axis in zip(*points)))
    if not finite(span):
        raise ValueError(f"{shot}: motion outside numeric range")
    if span < spec.get("min_span_px", 0):
        issues.append(dict(code="motion_span", shot=shot, range=[first, f], span_px=span))
    return dict(shot=shot, range=[first, f], span_px=span, max_step_px=peak, step_end_frame=end)


def output(spec, frames, fps, issues):
    video = ("frames", "fps", "duration_s")
    audio = ("rate", "samples_per_channel")
    sync = ("offset_samples_per_second", "max_offset_samples")
    fields(spec, video + audio + sync + ("max_duration_error_s",), video)
    limits(spec, "duration_s", "max_duration_error_s")
    if type(spec["frames"]) is not int or spec["frames"] < 0:
        raise ValueError("expected a nonnegative integer frame count")
    if frames != spec["frames"]:
        issues.append(dict(code="video_frames", expected=frames, actual=spec["frames"]))
    if frequency(spec["fps"]) != fps:
        issues.append(dict(code="video_fps", expected=str(fps), actual=spec["fps"]))
    duration = frames / fps
    if abs(spec["duration_s"] - float(duration)) > spec.get("max_duration_error_s", 1e-9):
        issues.append(dict(code="video_duration", expected=float(duration), actual=spec["duration_s"]))
    result = dict(spec)
    if any(k in spec for k in audio + sync):
        if (not all(type(spec.get(k)) is int for k in audio)
                or spec["rate"] <= 0 or spec["samples_per_channel"] < 0):
            raise ValueError("expected positive sample rate and nonnegative count per channel")
        # Use the full duration. Rounding each frame separately accumulates drift.
        expected = math.floor(duration * spec["rate"] + Fraction(1, 2))
        result["expected_samples_per_channel"] = expected
        if spec["samples_per_channel"] != expected:
            issues.append(dict(code="audio_samples", expected=expected, actual=spec["samples_per_channel"]))
    if any(k in spec for k in sync):
        offsets, limit = (spec.get(k) for k in sync)
        if (type(limit) is not int or limit < 0 or not isinstance(offsets, list)
                or len(offsets) != math.ceil(duration) or any(type(v) is not int for v in offsets)):
            raise ValueError("expected an integer offset per second and nonnegative integer max_offset_samples")
        for second, offset in enumerate(offsets):
            if abs(offset) > limit:
                issues.append(dict(code="audio_offset", second=second, offset_samples=offset))
    return result


def audit(config):
    plan = ("fps", "range", "shots")
    fields(config, plan + ("frames", "framing", "motion", "output"), plan)
    fps = frequency(config["fps"])
    issues = []
    result = timeline(config, issues)
    result.update(issues=issues, fps=config["fps"], range=config["range"],
                  duration_s=float(result["frames"] / fps),
                  scope="Plan and supplied measurements only. No image or audio decoding.")
    if "framing" in config:
        result["framing"] = framing(config["framing"], config["range"], issues)
    if "motion" in config:
        if not isinstance(config["motion"], list) or not config["motion"]:
            raise ValueError("expected a nonempty list of motion tracks")
        result["motion"] = [motion(track, config["shots"], issues) for track in config["motion"]]
    if "output" in config:
        result["output"] = output(config["output"], result["frames"], fps, issues)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.output.suffix.lower() != ".json" or args.output.exists():
            raise ValueError("expected a new .json report")
        report = audit(read(args.config))
        write_new(args.output, dict(config_sha256=digest(args.config), **report))
    except (OSError, ValueError, OverflowError, TypeError) as exc:
        parser.error(str(exc))
    print(report["frames"], "frames", report["plates"], "planned plates", len(report["issues"]), "issues")
    return int(bool(report["issues"]))


if __name__ == "__main__":
    raise SystemExit(main())
