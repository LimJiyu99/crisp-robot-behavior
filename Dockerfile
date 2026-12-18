# CRISP (ICRA 2026) public MuJoCo utilities -- headless demo image.
#
# The public release contains the MuJoCo-side parts of CRISP (robot structure
# analyzer, range-of-motion visual references, predefined-motion runner with
# MP4 recording, keyframe-based dual-view visual logger, and the standalone
# Reward-based Adaptive Search). The LLM/VLM modules are not released.
#
# The image downloads the Unitree G1 model from MuJoCo Menagerie (pinned
# commit, BSD-3-Clause) and builds a fixed-base copy of its scene so the
# humanoid stays upright while an arm moves. Rendering uses OSMesa (CPU).
#
# Build (from the repository root):
#   docker build -t osrr/limjiyu99__crisp-robot-behavior:demo .
# Run the demo (pytest + all example scripts on the G1, ~7 min on 3 CPUs;
# prints "[demo] RESULT: PASS|FAIL"):
#   docker run --rm --cpus=3 -e NVIDIA_VISIBLE_DEVICES=void \
#     --name osrr_crisp osrr/limjiyu99__crisp-robot-behavior:demo
# Keep the outputs (metadata, ROM images, MP4, keyframes) on the host:
#   mkdir -p out && docker run --rm --cpus=3 -e NVIDIA_VISIBLE_DEVICES=void \
#     -u "$(id -u):$(id -g)" -e CRISP_OUTPUT_DIR=/out -v "$PWD/out:/out" \
#     --name osrr_crisp osrr/limjiyu99__crisp-robot-behavior:demo
FROM python:3.11-slim-bookworm

ARG MENAGERIE_COMMIT=c78175e250ba36b0c131b8886bdce64eb77bb22a

RUN apt-get update \
    && apt-get install -y --no-install-recommends git ca-certificates libosmesa6 libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
        mujoco==3.3.0 numpy==2.2.6 Pillow==11.3.0 PyYAML==6.0.2 \
        imageio==2.37.0 imageio-ffmpeg==0.6.0 PyOpenGL==3.1.9 pytest==8.4.2

# Unitree G1 from MuJoCo Menagerie (sparse checkout of one pinned commit).
RUN git init -q /opt/menagerie \
    && cd /opt/menagerie \
    && git remote add origin https://github.com/google-deepmind/mujoco_menagerie.git \
    && git sparse-checkout set unitree_g1 \
    && git fetch -q --depth 1 --filter=blob:none origin "${MENAGERIE_COMMIT}" \
    && git checkout -q FETCH_HEAD \
    && rm -rf .git \
    && cd unitree_g1 \
    && sed -e '/<freejoint name="floating_base_joint"\/>/d' -e '/<keyframe>/,/<\/keyframe>/d' g1.xml > g1_fixed_base.xml \
    && sed 's#file="g1.xml"#file="g1_fixed_base.xml"#' scene.xml > scene_fixed_base.xml \
    && grep -q g1_fixed_base.xml scene_fixed_base.xml

WORKDIR /opt/crisp
COPY . /opt/crisp
RUN pip install --no-cache-dir --no-deps -e . \
    && useradd -m -u 1000 crisp

ENV MUJOCO_GL=osmesa \
    PYOPENGL_PLATFORM=osmesa

USER crisp
CMD ["bash", "/opt/crisp/docker/run_demo.sh"]
