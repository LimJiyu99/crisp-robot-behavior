"""RGB rendering and image-writing helpers."""

from __future__ import annotations

from pathlib import Path

import mujoco
import numpy as np
from PIL import Image


def render_rgb(renderer: mujoco.Renderer, data: mujoco.MjData, camera: mujoco.MjvCamera) -> np.ndarray:
    """Render one RGB image for ``data`` using a supplied camera."""

    renderer.update_scene(data, camera=camera)
    pixels = renderer.render()
    if pixels.ndim != 3 or pixels.shape[2] != 3:
        raise RuntimeError(f"Expected an RGB image, received array shape {pixels.shape}.")
    return pixels.copy()


def save_rgb_image(image: np.ndarray, output_path: str | Path) -> Path:
    """Save an RGB array as a PNG/JPEG-compatible image and return its path."""

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.asarray(image, dtype=np.uint8), mode="RGB").save(path)
    return path
