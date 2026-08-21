"""Renderer-independent camera framing tests."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from crisp_utils.camera import CameraSpec, make_camera
from crisp_utils.model_loader import load_model


ASSET = Path(__file__).parent / "assets" / "minimal_arm.xml"


def test_full_camera_uses_current_geometry_bounds() -> None:
    """Full-body framing follows geometry positions in the current simulation state."""

    session = load_model(ASSET)
    positions = np.asarray(session.data.geom_xpos, dtype=float)
    expected_center = (positions.min(axis=0) + positions.max(axis=0)) / 2.0
    expected_extent = np.linalg.norm(positions.max(axis=0) - positions.min(axis=0))
    camera = make_camera(
        session.model,
        CameraSpec(distance_multiplier=1.5, minimum_distance=0.0),
        data=session.data,
    )
    assert camera.lookat == pytest.approx(expected_center)
    assert camera.distance == pytest.approx(expected_extent * 1.5)
