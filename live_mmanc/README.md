# Verified delivery in the project simulation

Each timed folder under [delivery_runs](delivery_runs/) is one schedule. The red sphere and blue cylinder are free objects. Pickup, transport, placement, withdrawal and return are scored before reset. These records are from the new simulation. There is no hardware trial or video of the older historical studies.

| Folder | Role | Contents |
|---|---|---|
| [145435](delivery_runs/20261219_145435_pilot/) | First pilot | Two failures, with the original control snapshot |
| [145705](delivery_runs/20261219_145705_pilot/) | Second pilot | Two complete cycles after engineering changes |
| [150119](delivery_runs/20261219_150119_test/) | Primary | 19 of 20 complete, including 9 of 10 sphere and 10 of 10 cylinder deliveries |
| [193758](delivery_runs/20261219_193758_test/) | Display repeat | Same 20 layouts and same refusal in trial 012, with the live detector panels |

The primary and repeat runs share all 20 RGB and depth observations byte for byte. Of 20 compressed traces, 19 also match byte for byte. Count each layout once in the primary estimate. See each test folder for the plan, scoring table, summary, checksums and H.264 video covering the first two attempts. Video S1 is the primary recording. Video S2 is the repeat. Simulator windows alone were recorded. The pilot pairs do not enter the primary result.

## Verification

Use a disposable working copy with exact Git bytes. For each batch, verify its files with `sha256sum -c SHA256SUMS` inside its folder. The public copies abbreviate the interpreter home directory as `$HOME` and provide new file manifests. The original design hashes refer to the native line endings of the scene input. An exact input copy is provided under [inputs](../revision_20261220/inputs/). In an otherwise clean review copy at the repository root, use the following commands.

```bash
cp revision_20261220/inputs/src/nav_demo/urdf/scene_objects.urdf.xacro src/nav_demo/urdf/
bash live_mmanc/verify_delivery.sh --all
```

The verifier requires the original local Qwen assets for hash checking and the CUDA detector for frame replay. It refreshes audit files. Check manifests first. Historical source overrides under each batch's snapshot directory take precedence. The new runs use the supplied wrist model, whose origin, training view locations, labels and training metrics are recorded in [models](models/). See [fit_wrist.py](fit_wrist.py) for regeneration. Training images were generated transiently. The evaluated decision images and depth arrays are archived.

## Environment and model scope

Use WSL Ubuntu with WSLg, ROS Noetic, the project packages available via catkin, Gazebo Classic 11, RViz, Qt5 development tools, X11 utilities, Miniconda environment `pytorch` with a CUDA-enabled PyTorch installation, Ultralytics, SciPy, OpenCV and Tk. The [launcher](start.sh) reads the project workspace setup and opens both native 3D windows. Its setup script retrieves the specified Qwen2.5-7B-Instruct Q4_0 model and tokenizer and checks their hashes. Those model files are not redistributed. Run `bash live_mmanc/start.sh --delivery` in the repository root. The delivery button runs a new schedule. The original delivery driver assigns the opposite-table destination and home procedure after validating the three pickup actions. The demonstration does not call the hosted client.

The delivery controller evaluates the actual project map and robot visuals with a constrained planar drive, custom contact pads and analytic arm kinematics. It uses simulator base feedback, known stations and known shape priors. The two-table test is separate from the historical move_base and MoveIt records.

## Data layout

Each numbered trial contains JSON decisions, a wrist image and depth samples if reached, and the state array when dispatched. Read `numpy.load("trace.npz")["samples"].T / 1e7` for rows at 2 ms intervals. Zero-based slices use the Python convention. Each pose lists x, y, z, qx, qy, qz, qw. SI units apply.

| Columns | Signal |
|---|---|
| 0, 1 | Tick and phase |
| 2–8, 9–15, 16–22 | Base, selected object, wrist poses |
| 23–25, 26–33, 34–44 | Drive coordinates, arm and jaw positions, joint motor commands |
| 45–48 | Selected object contacts with the two fingers, support and other bodies |
| 49–52 | Robot–fixed contact count, penetration, simulation time, object index |
| 53–59, 60–61, 67 | Other object pose, selected object contact with each table, other forbidden contacts |

See [delivery_motion.cc](delivery_motion.cc), [delivery.py](delivery.py) and [delivery_audit.py](delivery_audit.py) for exact signals, thresholds and the separate verifier. Weight provenance and upstream terms are those of [Ultralytics YOLOv8](https://github.com/ultralytics/ultralytics) and [Qwen](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF).