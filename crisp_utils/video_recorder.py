"""Frame-rate controlled video recording for RGB MuJoCo renders."""

from __future__ import annotations

from pathlib import Path

import imageio.v2 as imageio
import numpy as np


class VideoRecorder:
    """Append RGB frames at a requested FPS and encode a standard video file."""

    def __init__(self, output_path: str | Path, fps: float) -> None:
        if fps <= 0:
            raise ValueError("Video FPS must be positive.")
        self.output_path = Path(output_path)
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        self.fps = float(fps)
        self._next_capture_time = 0.0
        self.frame_count = 0
        try:
            self._writer = imageio.get_writer(self.output_path, fps=self.fps)
        except Exception as exc:
            raise RuntimeError(
                f"Could not create video '{self.output_path}'. Install imageio-ffmpeg or choose a supported format: {exc}"
            ) from exc

    def capture_if_due(self, time_s: float, image: np.ndarray) -> bool:
        """Append an RGB frame when the requested frame period has elapsed."""

        if time_s + 1e-12 < self._next_capture_time:
            return False
        self._writer.append_data(np.asarray(image, dtype=np.uint8))
        self.frame_count += 1
        self._next_capture_time += 1.0 / self.fps
        return True

    def close(self) -> Path:
        """Finalize the video file and return its path."""

        self._writer.close()
        return self.output_path

    def __enter__(self) -> "VideoRecorder":
        """Enter a context manager."""

        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        """Finalize the writer on normal and exceptional exits."""

        self.close()
