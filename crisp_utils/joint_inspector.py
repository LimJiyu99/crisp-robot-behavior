"""Extract joint and actuator metadata directly from a MuJoCo model."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

import mujoco


def _name_or_fallback(model: mujoco.MjModel, object_type: mujoco.mjtObj, object_id: int, prefix: str) -> str:
    """Return an MJCF name, substituting a stable label for unnamed objects."""

    name = mujoco.mj_id2name(model, object_type, object_id)
    return name if name else f"{prefix}_{object_id}"


def _enum_name(enum_type: type, value: int) -> str:
    """Convert a MuJoCo enum value to a readable lower-case name."""

    try:
        name = enum_type(int(value)).name
        for prefix in ("mjJNT_", "mjTRN_", "mj"):
            if name.startswith(prefix):
                name = name[len(prefix) :]
                break
        return name.lower()
    except ValueError:
        return f"unknown_{int(value)}"


@dataclass(frozen=True)
class JointMetadata:
    """Publicly useful metadata for one MuJoCo joint."""

    name: str
    joint_id: int
    joint_type: str
    qpos_address: int
    dof_address: int
    limited: bool
    joint_range: list[float] | None


@dataclass(frozen=True)
class ActuatorMetadata:
    """Publicly useful metadata for one MuJoCo actuator."""

    name: str
    actuator_id: int
    transmission_type: str
    joint_name: str | None
    joint_id: int | None
    ctrl_limited: bool
    ctrl_range: list[float] | None


@dataclass(frozen=True)
class ModelMetadata:
    """Serializable joint/actuator inventory for a MuJoCo model."""

    timestep: float
    joints: list[JointMetadata]
    actuators: list[ActuatorMetadata]

    def to_dict(self) -> dict[str, object]:
        """Return JSON-serializable metadata."""

        return {
            "timestep": self.timestep,
            "joints": [asdict(joint) for joint in self.joints],
            "actuators": [asdict(actuator) for actuator in self.actuators],
        }


def actuator_joint_id(model: mujoco.MjModel, actuator_id: int) -> int | None:
    """Return a directly transmitted joint id, or ``None`` for non-joint actuators."""

    transmission = int(model.actuator_trntype[actuator_id])
    if transmission != int(mujoco.mjtTrn.mjTRN_JOINT):
        return None
    joint_id = int(model.actuator_trnid[actuator_id, 0])
    return joint_id if 0 <= joint_id < model.njnt else None


def inspect_model(model: mujoco.MjModel) -> ModelMetadata:
    """Collect joint and actuator names, addresses, limits, and direct mappings."""

    joints: list[JointMetadata] = []
    for joint_id in range(model.njnt):
        limited = bool(model.jnt_limited[joint_id])
        joint_range = [float(value) for value in model.jnt_range[joint_id]] if limited else None
        joints.append(
            JointMetadata(
                name=_name_or_fallback(model, mujoco.mjtObj.mjOBJ_JOINT, joint_id, "joint"),
                joint_id=joint_id,
                joint_type=_enum_name(mujoco.mjtJoint, int(model.jnt_type[joint_id])),
                qpos_address=int(model.jnt_qposadr[joint_id]),
                dof_address=int(model.jnt_dofadr[joint_id]),
                limited=limited,
                joint_range=joint_range,
            )
        )

    actuators: list[ActuatorMetadata] = []
    for actuator_id in range(model.nu):
        joint_id = actuator_joint_id(model, actuator_id)
        ctrl_limited = bool(model.actuator_ctrllimited[actuator_id])
        ctrl_range = [float(value) for value in model.actuator_ctrlrange[actuator_id]] if ctrl_limited else None
        actuators.append(
            ActuatorMetadata(
                name=_name_or_fallback(model, mujoco.mjtObj.mjOBJ_ACTUATOR, actuator_id, "actuator"),
                actuator_id=actuator_id,
                transmission_type=_enum_name(mujoco.mjtTrn, int(model.actuator_trntype[actuator_id])),
                joint_name=(
                    _name_or_fallback(model, mujoco.mjtObj.mjOBJ_JOINT, joint_id, "joint")
                    if joint_id is not None
                    else None
                ),
                joint_id=joint_id,
                ctrl_limited=ctrl_limited,
                ctrl_range=ctrl_range,
            )
        )
    return ModelMetadata(timestep=float(model.opt.timestep), joints=joints, actuators=actuators)


def save_metadata(metadata: ModelMetadata, output_path: str | Path) -> Path:
    """Write metadata JSON, creating its parent directory when necessary."""

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(metadata.to_dict(), indent=2), encoding="utf-8")
    return path


def format_metadata(metadata: ModelMetadata) -> str:
    """Format a concise console table without optional third-party dependencies."""

    lines = [f"Simulation timestep: {metadata.timestep:.6f} s", "", "Joints:"]
    for joint in metadata.joints:
        limits = str(joint.joint_range) if joint.joint_range is not None else "unlimited"
        lines.append(
            f"  [{joint.joint_id:>3}] {joint.name}: {joint.joint_type}, "
            f"qpos={joint.qpos_address}, dof={joint.dof_address}, range={limits}"
        )
    lines.append("")
    lines.append("Actuators:")
    for actuator in metadata.actuators:
        limits = str(actuator.ctrl_range) if actuator.ctrl_range is not None else "unlimited"
        joint = actuator.joint_name or "(not a direct joint actuator)"
        lines.append(
            f"  [{actuator.actuator_id:>3}] {actuator.name}: {actuator.transmission_type}, "
            f"joint={joint}, ctrlrange={limits}"
        )
    return "\n".join(lines)
