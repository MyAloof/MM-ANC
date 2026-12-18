# MM-ANC simulated acquisition study and verification

The [original paired ROS runs](../revision_20261213/PAIRED_RESULTS.md) and the [earlier stress test](../revision_20261213/EXPERIMENT_2B.md) are preserved. No historical episode could be regraded. All new runs are simulation-only. The cloud client was left unchanged.

## What the runs establish

| Study and condition | Starts | Retained | Secure / Marginal / Fail during hold | Secure / Marginal / Fail from lift onset |
|---|---:|---:|---:|---:|
| Original ROS stress configuration | 50 | 0 | 0 / 0 / 50 | No lift |
| M · direct closure, flat pad | 50 | 50 | 50 / 0 / 0 | 0 / 50 / 0 |
| O · open control for M | 10 | 0 | 0 / 0 / 10 | 0 / 0 / 10 |
| J · perturbed center estimate, flat pad | 20 | 20 | 20 / 0 / 0 | 0 / 20 / 0 |
| G · ramped closure, faceted pad | 50 | 50 | 50 / 0 / 0 | 50 / 0 / 0 |
| V · ramped closure, flat pad | 50 | 0 | 0 / 0 / 50 | 0 / 0 / 50 |
| N · open control for G | 10 | 0 | 0 / 0 / 10 | 0 / 0 / 10 |

Each series retains every assigned start, with no replacement, attachment, teleportation or manual rescue. No solver messages were recorded in the scored series. No real robot or prior video was used. Counts refer to this specific model, single target and layout distribution. The full ROS application has not demonstrated this success rate.

- **Primary test.** The locally fixed [protocol](PROTOCOL.md) defines the endpoint. M met the observed 75% target, with 50/50 retained and a 95% Wilson interval of 92.9–100%. Each of the 125,050 hold observations had two-sided finger contact and no other support. The minimum rise was 99.79 mm. Mean absolute arrival yaw error was 1.00 ± 0.19°. From lift onset, rotation reached about 16.78°, versus 6.17° from hold entry. The flat-pad result is sensitive to when stability measurement begins. With the jaws held open, none of the first ten matched lifts succeeded (two-sided exact McNemar p = 0.001953). All 20 offset trials retained the ball. The perturbations were applied to estimated coordinates, without altering the image.
- **Contact sensitivity.** A 0.35 rad/s command cap did not prevent momentary finger motion up to 0.4004 rad/s in M and 0.8397 rad/s in J. A subsequent [matched experiment](PADS.md) used a ramped target and 50 new layouts. Under this ramp, the flat pad lost all 50 balls after initially exceeding 50 mm. The faceted pad retained all 50 (95% Wilson interval 92.9–100%), with maximum full-lift drift 0.026 mm and rotation 0.016° after rounding up. All 50 discordant pairs favored the faceted pad (two-sided exact McNemar p = 1.7764 × 10⁻¹⁵). No measured ramped finger speed exceeded 0.35 rad/s to recording precision. Both the very small spread and the strong sensitivity to the contact surface are properties of this deterministic simulation. The study cannot identify a material or controller effect on hardware. The cap applies to motor commands. Joint velocities reconstructed from differences carry quantization and contact errors.
- **Coordination.** [Recounting 120 raw trials](paired_check.json) gives 54/60 versus 57/60 exact sequences, 6/9 navigation-only, 0/12 detection and 0/39 pickup tasks completed in each condition. Both conditions lost 35 pickup attempts at visual grounding, three at the sequence gate and one at timeout. No pickup service call followed. A separate [post hoc replay](REPLAY.md) covers every compatible recorded apple-pickup output. C1L retained 12/15, C2 retained 15/15. Three C1L outputs for HO10 failed the waypoint check. The 27 accepted outputs were sent to fresh M-type runs and all exceeded 10° rotation from lift onset. These are reused outputs and one supported task. Keep them separate from the original paired study.
- **Engineering pilots.** Three initial contact trials produced numerical solver errors despite apparent lifts. QuickStep pilots showed substantial slip. A further curved approximation lost all three targets. A flat contact segment then supported three retained lifts. Later, three ramped flat-pad pilots dropped the sphere, as did three trials with a torsional friction setting. All three ramped faceted pilots retained it. Pilots informed the protocols and were excluded from every scored denominator.

## Scope of the controlled fixture

The experimental scripts derive kinematics, bounds, pivots and arm collision meshes from the project. The working arm configuration is generated in a temporary world. Gazebo 11 ODE handles all physics. PyBullet 3.2.7 supplies only the ideal overhead RGB-D rendering. The YOLOv8n weights and class dictionary come from the project. The direct-closure top labels were sports ball (46) and frisbee (4), both mapped to apple. This is a known-radius red proxy. RGB-D fitting uses the pixels in a proposal. No world-space target point is supplied to inverse kinematics. The overhead image lacks occlusion from the robot. Noise, other objects, unknown radius, general-purpose path planning, full wheel dynamics, self-collision and global navigation remain untested. This is a change of apparatus from the ROS/MoveIt stress test. The 0.38 m stand, planar chassis, calibrated overhead view and bounded joint motors were introduced together.

The 110 ramped runs isolate the simulated pad geometry within matched pairs. Facets change the modeled finger collision surfaces. Performance may depend strongly on solver, step size, material assumptions, target shape and contact discretization. The stand has no surrounding physical floor. Negative free-fall heights after loss of support are retained for auditing but are not meaningful measures of grasp quality. The [height plot](figures/figure8.pdf) limits the vertical display to −5 mm and above. The raw 2 ms data determine all scores.

## Data and reproducibility

| Archive | Content |
|---|---|
| [retention80.zip](data/retention80.zip) | M, O and J. [Grades](data/trials.csv) and [summary](data/summary.json) |
| [lane0.zip](data/lane0.zip), [lane1.zip](data/lane1.zip) | G, V and N in two acquisition processes by layout parity. [Grades](data/pad_trials.csv) and [summary](data/pad_summary.json) |
| [replay30.zip](data/replay30.zip) | Archived response identifiers and hashes, 27 execution traces and three rejections. [Grades](data/replay.csv) |

Each executed ID has a JSON metadata file, one RGB PNG, a depth array in metres (depth.npz, key z), and a trace array (.npz, key samples). Decode the trace using `np.load(file)['samples'].T / 1e7`. Positions are metres, angles radians and quaternions xyzw. Every simulator update is present. Zero-indexed columns follow this schema.

| Columns | Field |
|---|---|
| 0, 1 | Tick and phase. 0 initialization, 1 approach, 2 alignment, 3 pregrasp, 4 descent, 5 closing or open control, 6 ascent, 7 hold |
| 2–8, 9–15, 16–22 | World poses of base, sphere and wrist |
| 23–33 | Joint coordinates for planar x, y, yaw, six axes and two fingers |
| 34–44 | Velocity setpoints in the same order |
| 45–49 | Active contact-point counts for ball with each finger, ball with stand, ball with other bodies, robot with stand |
| 50, 51 | Maximum contact depth in the step and simulation seconds since process start |

The constant tool offset cancels in relative displacement. The audits transform the sphere into the moving wrist frame and compare quaternions by angular distance. Phase 7 has 2501 samples, exactly 5.000 s between first and last. Duration includes the 2.2 s setup. Wall time includes process launch and data handling and is not comparable to the paired ROS timing.

### Check the published records

Run from the repository root in WSL Ubuntu 20.04 and the Miniconda pytorch environment. Measured versions were Python 3.10.20, torch 2.10.0+cu128, CUDA on GeForce RTX 5060, NumPy 2.2.6, SciPy 1.15.3, Pillow 12.1.1, Ultralytics 8.4.26, PyBullet 3.2.7, Matplotlib 3.10.8 and Gazebo 11.15.1. The numeric audits require only NumPy, SciPy and Pillow. The optional --replay flag additionally checks source hashes, re-runs YOLO on each stored image and reconstructs the commanded position. It requires PyBullet, Ultralytics, PyTorch, CUDA and the project source files. Use a checkout preserving original bytes.

```bash
source ~/miniconda3/etc/profile.d/conda.sh
conda activate pytorch
D=revision_20261218
T=$(mktemp -d)
(cd "$D" && sha256sum -c SHA256SUMS)
python "$D/scripts/check_paired.py" > "$T/paired_check.json"
python "$D/scripts/audit.py" "$D/data/retention80.zip" "$T"
python "$D/scripts/audit_pads.py" "$D/data" "$T"
python "$D/scripts/bridge.py" check "$D/data/replay30.zip" > "$T/replay.csv"
for f in trials.csv summary.json pad_trials.csv pad_summary.json replay.csv; do cmp "$T/$f" "$D/data/$f"; done
cmp "$T/paired_check.json" "$D/paired_check.json"
python "$D/scripts/plot_height.py"
```

The plot script regenerates the PDF and SVG. Matplotlib metadata may change their checksums. In a stand-alone materials bundle, place revision_20261213 and revision_20261218 next to each other. In a repository download the original paired data can remain zipped.

### Run new trials in a separate directory

Use the same environment with the Gazebo development headers, pkg-config, g++ and matching detector weights installed. The paired language study has [its own reproduction instructions](../revision_20261213/PAIRED_RESULTS.md). The acquisition scripts perform no hosted requests. Each process uses a private master on the local machine. Run these commands sequentially. The original two lanes ran concurrently with distinct local masters.

```bash
set -e
source ~/miniconda3/etc/profile.d/conda.sh
conda activate pytorch
D=revision_20261218
T=$(mktemp -d)
export TMPDIR="$T" YOLO_CONFIG_DIR="$T/yolo" PYTHONDONTWRITEBYTECODE=1
mkdir -p "$YOLO_CONFIG_DIR"
export GAZEBO_MASTER_URI=http://127.0.0.1:11467 GAZEBO_IP=127.0.0.1 GAZEBO_MODEL_DATABASE_URI=''
g++ -O2 "$D/scripts/ode.cc" $(pkg-config --cflags --libs gazebo) -o "$T/ode"
python "$D/scripts/design.py" > "$T/design.json"
cmp "$T/design.json" "$D/design.json"
python "$D/scripts/run.py" "$T/ode" "$D/design.json" "$T/series"
python "$D/scripts/audit.py" "$T/series" "$T/new" --replay
python "$D/scripts/bridge.py" run "$T/replay" "$T/ode" "$T/series"
python "$D/scripts/bridge.py" check "$T/replay" --replay > "$T/new/replay.csv"
python "$D/scripts/pad_study.py" plan > "$T/pads_design.json"
cmp "$T/pads_design.json" "$D/pads_design.json"
for i in 0 1; do
  export GAZEBO_MASTER_URI="http://127.0.0.1:1147$i"
  python "$D/scripts/pad_study.py" "$i" "$T/ode" "$T/lane$i" "$T/series"
done
python "$D/scripts/audit_pads.py" "$T" "$T/new" --replay
```

Inspect the new diagnostics and compare summary statistics before interpreting any rerun. Timing, solver behavior and image predictions may vary with the environment. The published files and code hashes identify the actual measurements.
