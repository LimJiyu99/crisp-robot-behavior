"""Loading and resetting MuJoCo models without robot-specific globals."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import mujoco


class ModelLoadError(RuntimeError):
    """Raised when a requested MuJoCo model cannot be prepared."""


@dataclass
class ModelSession:
    """A MuJoCo model, its mutable state, and the resolved source path."""

    model: mujoco.MjModel
    data: mujoco.MjData
    path: Path

    @property
    def timestep(self) -> float:
        """Return the model simulation timestep in seconds."""

        return float(self.model.opt.timestep)


def load_model(model_path: str | Path) -> ModelSession:
    """Load an XML/MJCF file and create an initialized ``MjData`` instance.

    Args:
        model_path: Existing XML or MJCF path.  Include files are resolved by
            MuJoCo relative to this file.

    Raises:
        ModelLoadError: If the path is invalid or MuJoCo rejects the model.
    """

    path = Path(model_path).expanduser()
    if not path.is_file():
        raise ModelLoadError(
            f"MuJoCo model was not found: {path}. Set 'model_path' in the "
            "configuration to an existing XML or MJCF file."
        )
    if path.suffix.lower() not in {".xml", ".mjcf"}:
        raise ModelLoadError(
            f"Unsupported model suffix '{path.suffix}' for {path}. Expected .xml or .mjcf."
        )
    try:
        model = mujoco.MjModel.from_xml_path(str(path))
        data = mujoco.MjData(model)
        mujoco.mj_resetData(model, data)
        mujoco.mj_forward(model, data)
    except Exception as exc:  # MuJoCo raises multiple implementation-specific errors.
        raise ModelLoadError(f"MuJoCo could not load '{path}': {exc}") from exc

    if model.opt.timestep <= 0:
        raise ModelLoadError(f"Model '{path}' has a non-positive timestep: {model.opt.timestep}.")
    return ModelSession(model=model, data=data, path=path)


def reset_simulation(session: ModelSession) -> None:
    """Reset a session to its model default state and run forward kinematics."""

    mujoco.mj_resetData(session.model, session.data)
    mujoco.mj_forward(session.model, session.data)


def create_renderer(session: ModelSession, width: int = 640, height: int = 480) -> mujoco.Renderer:
    """Create an off-screen renderer with validated dimensions.

    The caller owns the renderer and should call ``close()`` when finished.
    """

    if width <= 0 or height <= 0:
        raise ValueError(f"Renderer dimensions must be positive; received {width}x{height}.")
    try:
        return mujoco.Renderer(session.model, width=width, height=height)
    except Exception as exc:
        raise ModelLoadError(
            "MuJoCo renderer creation failed. Configure a supported off-screen "
            f"OpenGL backend and retry ({exc})."
        ) from exc
