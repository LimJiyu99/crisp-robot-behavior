"""Safe, predefined actuator trajectories; no generated Python is executed."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

import numpy as np
import yaml


ControlValues = dict[str, float]


@dataclass(frozen=True)
class TrajectoryPoint:
    """One timestamped actuator-control snapshot."""

    time: float
    controls: ControlValues


@dataclass(frozen=True)
class PredefinedTrajectory:
    """A target pose, piecewise linear path, or sinusoidal actuator trajectory."""

    kind: str
    duration: float
    points: tuple[TrajectoryPoint, ...] = ()
    actuator: str | None = None
    amplitude: float = 0.0
    frequency_hz: float = 0.0
    offset: float = 0.0

    def control_at(self, time_s: float) -> ControlValues:
        """Return named actuator values at a non-negative simulation time."""

        if time_s < 0:
            raise ValueError("Trajectory time cannot be negative.")
        if self.kind == "sinusoidal":
            assert self.actuator is not None
            return {
                self.actuator: float(
                    self.offset + self.amplitude * np.sin(2.0 * np.pi * self.frequency_hz * time_s)
                )
            }
        if not self.points:
            return {}
        if self.kind == "target_pose" or len(self.points) == 1 or time_s <= self.points[0].time:
            return dict(self.points[0].controls)
        if time_s >= self.points[-1].time:
            return dict(self.points[-1].controls)

        for left, right in zip(self.points, self.points[1:]):
            if left.time <= time_s <= right.time:
                denominator = right.time - left.time
                fraction = 0.0 if denominator == 0 else (time_s - left.time) / denominator
                names = set(left.controls) | set(right.controls)
                return {
                    name: float(
                        left.controls.get(name, 0.0)
                        + fraction * (right.controls.get(name, left.controls.get(name, 0.0)) - left.controls.get(name, 0.0))
                    )
                    for name in names
                }
        return dict(self.points[-1].controls)


def _controls(raw: object) -> ControlValues:
    if not isinstance(raw, Mapping) or not raw:
        raise ValueError("Trajectory controls must be a non-empty mapping of actuator names to numeric values.")
    controls: ControlValues = {}
    for name, value in raw.items():
        if not isinstance(name, str) or not name:
            raise ValueError("Trajectory actuator names must be non-empty strings.")
        controls[name] = float(value)
    return controls


def target_pose(controls: Mapping[str, float], duration: float) -> PredefinedTrajectory:
    """Create a constant target-pose trajectory for ``duration`` seconds."""

    if duration <= 0:
        raise ValueError("Target-pose duration must be positive.")
    return PredefinedTrajectory(
        kind="target_pose", duration=float(duration), points=(TrajectoryPoint(0.0, _controls(controls)),)
    )


def piecewise_trajectory(points: list[TrajectoryPoint]) -> PredefinedTrajectory:
    """Create a linearly interpolated trajectory from strictly increasing timestamps."""

    if len(points) < 2:
        raise ValueError("A piecewise trajectory requires at least two timestamped points.")
    previous = -1.0
    snapshots: list[TrajectoryPoint] = []
    accumulated: ControlValues = {}
    for point in points:
        if point.time < 0 or point.time <= previous:
            raise ValueError("Piecewise trajectory times must be non-negative and strictly increasing.")
        previous = point.time
        accumulated.update(_controls(point.controls))
        snapshots.append(TrajectoryPoint(float(point.time), dict(accumulated)))
    return PredefinedTrajectory(kind="piecewise", duration=snapshots[-1].time, points=tuple(snapshots))


def sinusoidal_trajectory(
    actuator: str, amplitude: float, frequency_hz: float, duration: float, offset: float = 0.0
) -> PredefinedTrajectory:
    """Create a one-actuator sinusoidal trajectory."""

    if not actuator:
        raise ValueError("A sinusoidal trajectory needs an actuator name.")
    if frequency_hz <= 0 or duration <= 0:
        raise ValueError("Sinusoidal frequency_hz and duration must be positive.")
    return PredefinedTrajectory(
        kind="sinusoidal",
        duration=float(duration),
        actuator=actuator,
        amplitude=float(amplitude),
        frequency_hz=float(frequency_hz),
        offset=float(offset),
    )


def trajectory_from_mapping(specification: Mapping[str, Any]) -> PredefinedTrajectory:
    """Parse one explicitly declared target-pose, piecewise, or sinusoidal trajectory."""

    kind = str(specification.get("type", "")).lower()
    if kind in {"target_pose", "pose"}:
        return target_pose(_controls(specification.get("controls")), float(specification.get("duration", 0)))
    if kind in {"piecewise", "timestamps"}:
        raw_points = specification.get("points")
        if not isinstance(raw_points, list):
            raise ValueError("A piecewise trajectory requires a 'points' list.")
        return piecewise_trajectory(
            [
                TrajectoryPoint(time=float(point["time"]), controls=_controls(point.get("controls")))
                for point in raw_points
                if isinstance(point, Mapping)
            ]
        )
    if kind in {"sinusoidal", "sine"}:
        return sinusoidal_trajectory(
            actuator=str(specification.get("actuator", "")),
            amplitude=float(specification.get("amplitude", 0)),
            frequency_hz=float(specification.get("frequency_hz", 0)),
            duration=float(specification.get("duration", 0)),
            offset=float(specification.get("offset", 0)),
        )
    raise ValueError("Trajectory type must be 'target_pose', 'piecewise', or 'sinusoidal'.")


def load_trajectory(path: str | Path) -> PredefinedTrajectory:
    """Load a trajectory from YAML, JSON, or CSV with a ``timestamp`` column.

    CSV column names other than ``timestamp`` or ``time`` are interpreted as
    actuator names.  Empty cells hold the actuator's previous value.
    """

    input_path = Path(path)
    if not input_path.is_file():
        raise FileNotFoundError(f"Trajectory file not found: {input_path}")
    suffix = input_path.suffix.lower()
    if suffix in {".yaml", ".yml"}:
        raw = yaml.safe_load(input_path.read_text(encoding="utf-8"))
        if not isinstance(raw, Mapping):
            raise ValueError("YAML trajectory must contain a mapping.")
        return trajectory_from_mapping(raw)
    if suffix == ".json":
        raw = json.loads(input_path.read_text(encoding="utf-8"))
        if not isinstance(raw, Mapping):
            raise ValueError("JSON trajectory must contain a mapping.")
        return trajectory_from_mapping(raw)
    if suffix == ".csv":
        with input_path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames is None:
                raise ValueError("CSV trajectory has no header.")
            time_column = "timestamp" if "timestamp" in reader.fieldnames else "time"
            if time_column not in reader.fieldnames:
                raise ValueError("CSV trajectory needs a 'timestamp' or 'time' column.")
            points: list[TrajectoryPoint] = []
            for row in reader:
                controls = {
                    name: float(value)
                    for name, value in row.items()
                    if name != time_column and value not in (None, "")
                }
                points.append(TrajectoryPoint(float(row[time_column]), controls))
        return piecewise_trajectory(points)
    raise ValueError(f"Unsupported trajectory file extension '{suffix}'.")
