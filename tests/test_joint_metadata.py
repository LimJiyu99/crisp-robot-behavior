"""Model-loading and direct joint/actuator metadata tests."""

from __future__ import annotations

from pathlib import Path

from crisp_utils.joint_inspector import inspect_model, save_metadata
from crisp_utils.model_loader import load_model


ASSET = Path(__file__).parent / "assets" / "minimal_arm.xml"


def test_load_and_inspect_minimal_model(tmp_path: Path) -> None:
    """The authored test model exposes one named limited hinge and actuator."""

    session = load_model(ASSET)
    assert session.timestep == 0.01
    metadata = inspect_model(session.model)
    hinge = next(joint for joint in metadata.joints if joint.name == "hinge")
    actuator = next(item for item in metadata.actuators if item.name == "hinge_position")
    assert hinge.qpos_address == 0
    assert hinge.joint_range == [-1.0, 1.0]
    assert actuator.joint_name == "hinge"
    assert actuator.ctrl_range == [-1.0, 1.0]
    output = save_metadata(metadata, tmp_path / "metadata.json")
    assert output.is_file()
