#!/usr/bin/env bash
# Headless CRISP demo: unit tests, then every public utility on the Unitree G1.
# Outputs go to $CRISP_OUTPUT_DIR (default: a new mktemp directory).
# Prints "[demo] RESULT: PASS" or "[demo] RESULT: FAIL" and exits 0 or 1.
set -uo pipefail

REPO_DIR="${CRISP_REPO_DIR:-/opt/crisp}"
OUT="${CRISP_OUTPUT_DIR:-$(mktemp -d -t crisp_demo.XXXXXX)}"
mkdir -p "$OUT"
CONFIG="$OUT/g1_wave.yaml"
sed "s#OUTPUT_DIR_PLACEHOLDER#$OUT/g1#" "$REPO_DIR/docker/g1_wave.yaml" > "$CONFIG"
cd "$REPO_DIR" || exit 1

status=0
step() {
    echo
    echo "[demo] === $1 ==="
    shift
    if ! "$@"; then
        echo "[demo] step failed: $*"
        status=1
    fi
}

echo "[demo] MUJOCO_GL=${MUJOCO_GL:-unset}  output: $OUT"
step "pytest (synthetic one-joint fixture)" env PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q -p no:cacheprovider
step "Robot Structure Analyzer: joint metadata" python examples/inspect_robot.py --config "$CONFIG"
step "ROM visual references: right_shoulder_roll_joint" python examples/visualize_joint_range.py --config "$CONFIG"
step "ROM visual references: right_elbow_joint" python examples/visualize_joint_range.py --config "$CONFIG" --target right_elbow_joint
step "Predefined motion (wave) + MP4" python examples/run_predefined_motion.py --config "$CONFIG"
step "Keyframe-based visual logger" python examples/extract_motion_keyframes.py --config "$CONFIG"
step "Reward-based Adaptive Search (RAS)" python examples/run_ras_demo.py

echo
echo "[demo] === output check ==="
python "$REPO_DIR/docker/check_outputs.py" "$OUT/g1" || status=1

if [ "$status" -eq 0 ]; then
    echo "[demo] RESULT: PASS"
else
    echo "[demo] RESULT: FAIL"
fi
exit "$status"
