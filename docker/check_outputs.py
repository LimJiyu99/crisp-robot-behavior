"""Check the files written by the CRISP demo and print a short summary."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import imageio.v3 as iio
import numpy as np


def main(root: Path) -> int:
    """Return 0 when every expected demo output exists and is non-trivial."""

    problems: list[str] = []
    metadata = json.loads((root / "metadata.json").read_text(encoding="utf-8"))
    print(f"metadata.json: top-level keys {sorted(metadata)}")

    for target in ("right_shoulder_roll_joint", "right_elbow_joint"):
        images = sorted((root / "joint_ranges" / target).glob("*.png"))
        print(f"joint_ranges/{target}: {len(images)} images")
        if len(images) != 6:
            problems.append(f"{target}: expected 6 ROM images, found {len(images)}")
        for image_path in images:
            if float(np.asarray(iio.imread(image_path)).std()) < 1.0:
                problems.append(f"{image_path.name} looks blank")

    run = json.loads((root / "predefined_motion" / "trajectory_run.json").read_text(encoding="utf-8"))
    samples = run["samples"]
    print(f"trajectory_run.json: {len(samples)} samples over {run['duration']:.3f} s (dt={run['timestep']})")
    if len(samples) < 200:
        problems.append("too few trajectory samples")

    video = root / "predefined_motion" / "predefined_motion.mp4"
    size = video.stat().st_size if video.is_file() else 0
    print(f"predefined_motion.mp4: {size} bytes")
    if size < 10000:
        problems.append("video missing or too small")

    keyframe_json = root / "keyframes" / "keyframes.json"
    keyframes = json.loads(keyframe_json.read_text(encoding="utf-8")).get("keyframes", [])
    pngs = sorted((root / "keyframes").rglob("*.png"))
    print(f"keyframes.json: {len(keyframes)} keyframes, {len(pngs)} images")
    for entry in keyframes:
        print(f"  t={float(entry.get('timestamp', 0.0)):.3f} s  {entry.get('reason', '-')}")
    if len(pngs) < 2:
        problems.append("fewer than two keyframe images")

    for problem in problems:
        print(f"[check] {problem}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
