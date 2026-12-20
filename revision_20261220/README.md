# From Action Sequences to Verified Delivery in Simulated Mobile Manipulation

Review index for the simulation study. The exact Git commit identifies the archive. No tests on physical robots are claimed. Videos document the new delivery work only. The historical pilot records and the new controlled tests have separate denominators.

## Supplement index

| Item | File and interpretation |
|---|---|
| Table S1 | [All historical navigation summaries](Table_S1.csv). Six groups, three analyses per group, including removed IDs, actual sample sizes, intervals, normality and standardized contrasts. [Figure 5](Figure_5.pdf) uses all 180 rows. |
| Table S2 | [Paired delivery attempts](pairs/audit.csv), [summary](pairs/audit.json), [schedule](pairs/design.json), [unavailable requests](pairs/guard.json). All 40 assigned conditions are included. |
| Table S3 | [Matched navigation starts](nav/audit.csv), [summary](nav/audit.json), [schedule](nav/design.json). All 96 planned starts are included. [Eight pilot starts](pilot_140122/audit.csv) are separate. |
| Table S4 | [Depth-noise sensitivity](Table_S4.csv) with [frozen inputs and seed](noise_design.json). Twenty recorded views, each with one clean fit and ten paired perturbations at each of three noise scales. No additional deliveries. |
| Dataset S1 | [Historical CSVs and ROS experiments](../revision_20261213/). See [paired records](../revision_20261213/data/paired_trials.csv) and [command descriptions](../revision_20261213/data/coordination_instructions.json). |
| Dataset S2 | [Acquisition and contact fixture](../revision_20261218/), including the [direct closure](../revision_20261218/data/trials.csv) and [ramped closure](../revision_20261218/data/pad_trials.csv) tables with two stability windows. |
| Dataset S3 | [Delivery signals and source guide](../live_mmanc/), [primary](../live_mmanc/delivery_runs/20261219_150119_test/), [display repeat](../live_mmanc/delivery_runs/20261219_193758_test/), [new pairs](pairs/) and [matched navigation](nav/). |
| Video S1 | [Primary trials 001–002](../live_mmanc/delivery_runs/20261219_150119_test/Delivery_Gazebo_RViz_001-002.mp4). |
| Video S2 | [Display trials 001–002](../live_mmanc/delivery_runs/20261219_193758_test/Delivery_Gazebo_RViz_001-002.mp4), including live wrist detections. |

## How to interpret the records

The earlier ROS experiment compared parsers in a stack that did not supply an actionable pose for many tasks. The 20 primary deliveries reused ID08, ID10, HO01 and HO05, all previously parsed correctly by both parsers. The delivery system changes the camera pipeline, drive, routing, arm control and contact geometry. It receives station coordinates and uses simulator link poses for base and wrist feedback. The parser generates the pickup sequence. The controller handles the opposite-table target and home procedure.

The new comparison pairs one distinct instruction with one new layout. Each parser receives each pair once. Eligible requests were 20/20 for Qwen and 16/20 for rules. All 36 actuated pickups were Secure. Full acceptance was 19/20 versus 15/20, with four Qwen-only completions, 15 joint completions and one joint failure. All four discordances involved transfer wording. The two-sided exact test gives p = 0.125. No general language advantage follows from these data. In C17 (025 and 026), one jaw reached 0.35085 rad/s at 68.32 simulated seconds during transport, above the 0.350051 acceptance limit. We retained both failures. The 20 new frames used in Table S4 were the first available decision frame per case. Successful noise-perturbed fits are repeated measurements on those images.

The navigation test uses the installed ROS Noetic TebOptimalPlanner core with the project YAML, footprint and two table polygons. It has a common 16 s deadline plus one second at rest, with rail-joint feedback and separate Gazebo world-pose logging. The terminal comparison does not represent a full move_base or localization benchmark. Direct 3 mm TEB had smaller final XY error than staged proportional control in all 24 blocks. Both were within 10 mm in 24/24. The 100 mm direct and staged pulse conditions were within 10 mm in 0/24 each. The median paired difference (staged P minus 3 mm TEB) was 2.39 mm. The table and open target at each length share a heading perturbation. We additionally report the 12 length-level contrasts. The recorded state array columns, command fields, plan and primary contrast are specified in [design.json](nav/design.json).

A Gazebo camera adjustment timed out before trial 089 was initialized. The 88 completed trials were preserved. [Continuation metadata](nav/continuation.json) records the resumption of the last eight scheduled starts. The temporary dispatcher consisted of the exact bytes of [matched_nav.py](matched_nav.py) followed by [this suffix](nav/continuation_dispatcher.txt) calling [resume_nav.py](resume_nav.py). The trial function and optimizer were unchanged. World-file hashes include resolved paths and can differ on another machine.

## Checking and reproducing the study

Use a full checkout with converted line endings disabled, preferably on a Linux filesystem. Checksum checks use the raw bytes. In a new working copy at the repository root, copy the supplied native input over the normalized checkout version before running the source verifiers. The two scene descriptions differ only by line endings.

```bash
source ~/miniconda3/etc/profile.d/conda.sh
conda activate pytorch
export PYTHONDONTWRITEBYTECODE=1
cp revision_20261220/inputs/src/nav_demo/urdf/scene_objects.urdf.xacro src/nav_demo/urdf/
python revision_20261220/crosscheck.py
```

The read-only script checks row counts, matching, selected statistics, source fingerprints and manifests. Each batch also supports `sha256sum -c SHA256SUMS` from its directory. In disposable copies, the following commands regenerate analyses and may overwrite their tables or figures.

```bash
python revision_20261220/historical.py
python revision_20261220/nav_audit.py
python revision_20261220/paired_audit.py
python revision_20261220/depth_sensitivity.py
python revision_20261220/plates.py /tmp/mmanc-figures
```

The paired audit needs a CUDA device for detector replay. The study used WSL Ubuntu 20.04 with WSLg, ROS Noetic, Gazebo 11.15.1, ODE, RViz, teb_local_planner 0.9.1, g++, Qt5Widgets, X11, pkg-config and a configured catkin workspace. The Miniconda pytorch environment used Python 3.10.20, PyTorch 2.10.0+cu128, torchvision 0.25.0+cu128, Triton 3.6.0, Ultralytics 8.4.26, NumPy 2.2.6, SciPy 1.15.3, OpenCV 4.13.0, Matplotlib 3.10.8 and Pillow 12.1.1 on an RTX 5060. The [dependency panel](../live_mmanc/prepare.py) prepares gguf and tokenizers and verifies external Qwen files. The wrist weights and training metadata are [here](../live_mmanc/models/).

For fresh execution, make a second checkout with the same environment and native scene copy. Build the ROS workspace for the local installation. Keep the archive intact. In this second working copy rename the existing output directories `revision_20261220/pairs` and `revision_20261220/nav` before launching `bash revision_20261220/start.sh` from the root. The GUI refuses to replace existing result directories. Use the four buttons in order of need. 配对 × 40 runs the paired schedule, 配对复核 verifies it and runs noise replay, 导航预试 runs pilot controls and 导航验证 runs the 96-start schedule. Keep Gazebo, RViz and the controller visible. The two manual input fields are inherited from the demonstration and are ignored by fixed schedules. The application removes its transient build and ROS logs on exit. Exact binary reproduction of trajectories on different installations is not assumed.

OpenAI Codex assisted with implementation, operation of the simulator, analysis and writing. Qwen was evaluated as a local parser. No hosted response was substituted for a failed local attempt.
