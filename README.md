# MM-ANC: simulated mobile manipulation

This project combines language task coordination, autonomous navigation, YOLO perception and MoveIt manipulation in ROS/Gazebo. **All experimental work is simulation-only. No physical-robot results or historical experiment videos are available.**

## Manuscript and revision status

**From Action Sequences to Verified Delivery in Simulated Mobile Manipulation**

Changjiang Jiang, Haotian Ma, Shuang Wang, Mingyu He, Zihan Zeng, Yutong Li, Jiahao Bai, Yifei Chen and Liaoyuan Zhu.

This study is being prepared for **Robotics (MDPI)**. Cite it as an unpublished draft. The Git commit identifies the data snapshot.

The [new acquisition study](revision_20261218/) tests the terminal approach, YOLO localization, closure and sustained lift on an unrestrained sphere. In a modified Gazebo fixture, 50/50 ramped faceted-pad trials retained the sphere and 0/50 matched flat-pad trials did. The earlier integrated ROS attempts stopped before closure. Keep these denominators separate.

## Full-cycle delivery and matched controls

The [review index](revision_20261220/) maps Tables S1–S4, Datasets S1–S3 and Videos S1–S2 to the public records. See the [visible simulator guide](live_mmanc/) for the project robot, wrist detector, case files and signal definitions.

- The primary delivery run passed **19/20** complete cycles, including opposite-table placement and return. The live-display run repeated the same 20 layouts. Do not pool them as 40 independent layouts.
- On 20 new matched bilingual command–layout pairs, the local Qwen parser passed **19/20** full cycles and the keyword parser passed **15/20** (two-sided exact p = 0.125). The four discordances were transfer expressions. Both failed C17 on the same jaw-speed criterion. The destination and return behavior are supplied by the controller.
- On 24 new matched navigation blocks, direct TEB with a 3 mm tolerance and staged P control both ended within 10 mm on 24/24 starts. Median world-frame errors were 0.58 and 2.98 mm, respectively. Tighter direct TEB yielded smaller residuals on every block. The local trajectory test used a common simulation clock and a constrained drive.

## What the available records establish

The [revision audit package](revision_20261213/) contains the recovered navigation and planning CSVs, explicit exclusion masks, paired analysis, plotting source and new simulated execution and detector records. Checksums and evidence limits are in [the audit manifest](revision_20261213/data/evidence_manifest.json).

### Navigation: 180 historical rows

Error is measured in the controller's **odometry frame**, not by independent world-frame metrology. `Ours_PID` is the historical label for the scheduled proportional controller; it does not imply active integral or derivative terms.

| Scenario | Logged condition | All trials | Error, mean ± SD (cm) | d against TEB |
|---|---|---:|---:|---:|
| Open space | Baseline_TEB | 30 | 6.35 ± 2.11 | — |
| Open space | Ablation_OpenLoop | 30 | 8.41 ± 2.25 | — |
| Open space | Ours_PID | 30 | 0.78 ± 0.17 | 3.72 |
| Near obstacle | Baseline_TEB | 30 | 2.98 ± 1.80 | — |
| Near obstacle | Ablation_OpenLoop | 30 | 4.73 ± 2.81 | — |
| Near obstacle | Ours_PID | 30 | **0.75 ± 0.15** | **1.74** |

All 180 endpoints contribute to [Figure 5](revision_20261220/Figure_5.pdf) and the primary summaries. [Table S1](revision_20261220/Table_S1.csv) retains two post hoc exclusion analyses for comparison. The historical P-control endpoints were all within 10 mm and none was below 3 mm. Their termination reasons cannot be recovered.

The inspected harness uses a fixed scenario/condition/trial order and `time.time()` for elapsed time. Historical clock traces, seeds and reset trajectories were not recovered. Elapsed times must not be described as verified simulation-clock durations.

### Planning service: 150 historical rows at 50 shared coordinates

| Logged condition label | Recorded service success |
|---|---:|
| RRTConnect | 27/50 |
| PRM | 31/50 |
| FMT | 28/50 |

These are paired coordinate outcomes: **19 all-unsuccessful, 25 all-successful and 6 discordant** triples. Cochran Q = 4.333; asymptotic p = 0.1146; exact conditional permutation p = **0.1770** (729 assignments). Exploratory exact McNemar p-values after Holm correction are 0.375, 1.000 and 0.500 for RRTConnect–PRM, RRTConnect–FMT and PRM–FMT, respectively. A nonsignificant result does not demonstrate equivalence.

The current caller sets a planner parameter, but the inspected pickup server does not explicitly select that planner. The executed algorithm identity was not independently logged. Results therefore describe **recorded labels**, not a verified causal comparison of three algorithms. Service success also does not demonstrate object acquisition.

[Figure 7(c)](revision_20261213/figures/figure7c.pdf) includes unsuccessful attempts inside the previously claimed boundary. Discordant X coordinates are 0.362, 0.384, 0.407, 0.384, 0.385 and 0.404 m. Boolean-only logs cannot distinguish planning failure, timeout or execution abort. The dashed 0.408 m line is a historical reference, not a universal workspace limit. [Complete revised Figure 7](revision_20261213/figures/figure7.pdf) is also available.

### Coordination ablation in Gazebo

The new comparison used **120 independently reset attempts**, paired by command and repetition. C1L is local Qwen2.5-7B-Instruct (Q4_0, greedy, at most 192 new tokens). C2 is the frozen rule parser. Both ran in WSL with PyTorch. The hosted qwen-plus client returned an access error before generation and was excluded. No manual interventions were made.

| Set | Parser | Valid | Exact | Completed | Parsing | Total (s) |
|---|---|---:|---:|---:|---:|---:|
| Chinese | C1L | 30/30 | 27/30 | 6/30 | 1.02 ± 0.28 s | 2.62 ± 1.52 |
| Chinese | C2 | 30/30 | 30/30 | 6/30 | 152.82 ± 688.18 µs | 1.75 ± 1.41 |
| English | C1L | 30/30 | 27/30 | 0/30 | 1.32 ± 0.06 s | 2.65 ± 1.12 |
| English | C2 | 30/30 | 27/30 | 0/30 | 30.76 ± 37.00 µs | 1.29 ± 1.10 |

Times are mean ± sample SD. Each condition includes ten Chinese instructions and ten English clauses adapted from [certafonso/gpsr-dataset](https://huggingface.co/datasets/certafonso/gpsr-dataset), repeated three times. All English commands require pickup, so language and endpoint difficulty differ together.

Two-sided exact McNemar tests used majority outcomes per command (at least two of three). Discordant counts favoring local inference versus the script were 1 vs 2 (p = 1) for sequences and 0 vs 0 (p = 1) for completion. The median paired difference in within-command median times was 1.24 s (C1L minus C2, two-sided exact Wilcoxon W = 3, n = 20, p = 9.53674e-06). These exploratory p-values are unadjusted. Early failure can shorten the time to termination.

Each condition completed the same two navigation commands in all three repetitions. One was the initial waypoint, already within tolerance. No detection or pickup task completed. There were no discordant command-level completion outcomes, so the conventional p = 1 supplies no evidence of equivalence. Missing usable poses stopped 44 local and 47 scripted attempts before pickup. The local model substituted bottle for cup on ID06 and used the unsupported waypoint name "table" on HO10. The rule parser missed the pickup action on HO06.

[Protocol](revision_20261213/PAIRED_PROTOCOL.md) · [Results and reproduction](revision_20261213/PAIRED_RESULTS.md) · [Trial CSV](revision_20261213/data/paired_trials.csv) · [Raw records](revision_20261213/data/paired120.zip)

The [earlier 60 rule-only attempts](revision_20261213/EXPERIMENT_2A.md) supplied 48 frames to the detector test. They are excluded from the paired analysis. No images from the paired study were used to change the detector test.

### Diagnostic ROS approaches with the original pickup interface

No historical episode trace or video supports relabeling the previous 45/50 claim. We ran **50 separately reset attempts in a new diagnostic configuration** with an unrestrained red sphere, one synchronized RGB-D observation after arrival, and a MoveIt pickup request only for an accepted depth pose. The effort controller, inertias and short approach are documented in [the protocol](revision_20261213/EXPERIMENT_2B.md). The pregoal starts within TEB tolerance. This is a stress series, not a validated estimate of historical performance or a hardware test.

- 17 rejected resets were logged separately. Mean absolute arrival heading error: 0.80 ± 0.50° across 50 arrivals.
- 22/50 attempts supplied a mapped target pose. Stopping stages: perception 28, execution failure 13, home failure 8, planning timeout (MoveIt −6) 1.
- Secure 0, Marginal 0, Fail 50. The criterion requires a 5 cm lift maintained for 5 simulation seconds. Upstream failures are not slips. No retained object was available for conditional stability analysis.

No attempt reached gripper closure. All 21 homing or approach aborts coincided with goal-tolerance violations.

[Per-attempt grades](revision_20261213/data/grasp_quality.csv) · [Trial summary](revision_20261213/data/stress_trials.csv) · [Raw records and images](revision_20261213/data/stress50/) · [Controller events](revision_20261213/data/controller_events.csv)

### Controlled acquisition and contact sensitivity

After the ROS stress test, a separate Gazebo fixture used project arm kinematics, a lower pedestal, a planar base, an idealized overhead RGB-D view, YOLOv8n class mapping, a known-radius sphere fit and force-limited joint motors. The modified fixture starts at the terminal approach. It omits global navigation, full wheel dynamics, robot occlusion, self-collision and the ROS/MoveIt pickup service. TinyRenderer supplies pixels and depth. Gazebo ODE supplies motion and contacts. There is no virtual attachment.

| Condition | Retained | Secure / Marginal / Fail during 5 s hold | Secure / Marginal / Fail from lift onset |
|---|---:|---:|---:|
| Flat pad, direct closure | 50/50 | 50 / 0 / 0 | 0 / 50 / 0 |
| Same, open control | 0/10 | 0 / 0 / 10 | 0 / 0 / 10 |
| Same, position offsets up to 5 mm per axis | 20/20 | 20 / 0 / 0 | 0 / 20 / 0 |
| Faceted pad, ramped closure | 50/50 | 50 / 0 / 0 | 50 / 0 / 0 |
| Flat pad, ramped closure | 0/50 | 0 / 0 / 50 | 0 / 0 / 50 |
| Faceted pad, open control | 0/10 | 0 / 0 / 10 | 0 / 0 / 10 |

Retention required a 50 mm lift sustained through a 5 s hold, with contact on both fingers and no other support. The direct closure produced approximately 16.78° rotation from ascent onset and momentary finger speeds above the command limit. A subsequent matched study used 50 fresh layouts and slower closure. All 50 pairs favored the faceted pad (exact two-sided McNemar p < 0.001). The 95% Wilson interval for its retention rate was 92.9–100%. Flat-pad lifts peaked near 58.9 mm and then dropped. These are results for a deterministic simulation with one known proxy shape. Contact geometry and the closure profile materially affected the result.

In the earlier 120 paired trials, **both parsers completed 0/39 pickup tasks**. A separate replay of every apple-pickup action list in the direct-closure fixture yielded 12/15 retained for C1L and 15/15 for C2. Three C1L sequences failed the waypoint check. Replay reuses model outputs and has no new inference times. It does not replace the original coordination results.

[Methods and reproduction](revision_20261218/README.md) · [Direct closure](revision_20261218/data/trials.csv) · [Paired pad test](revision_20261218/data/pad_trials.csv) · [Replay](revision_20261218/data/replay.csv) · [Figure 8](revision_20261218/figures/figure8.pdf) · [Checksums](revision_20261218/SHA256SUMS)

### New detector test: 98 target-present RGB frames

The original training split, denominator and frame predictions are missing. This **new** inference-only comparison uses COCO weights, zero local training or validation images, no augmentation, zero fine-tuning epochs and no learning rate. The [frame index](revision_20261213/data/frame_index.json) covers the preliminary and approach series (apple: 71; bottle: 15; cup: 12). Known-color masks, independent of model predictions, determine visibility and bounding boxes. Each criterion counts at most one hit per frame at confidence ≥0.10 and IoU ≥0.50. All columns use the same 98 views.

| Detector | Localized | Correct raw class | Correct after mapping | Mapped hit rate |
|---|---:|---:|---:|---:|
| YOLOv8n | 71 | 0 | 41 | 41.8% |
| YOLOv8s | 0 | 0 | 0 | 0.0% |
| YOLOv8m | 67 | 0 | 58 | 59.2% |
| SSD300 VGG16 | 72 | 0 | 71 | 72.4% |
| Faster R-CNN MobileNetV3 Large FPN | 64 | 0 | 0 | 0.0% |

Every mapped hit was on the red sphere. For example, SSD300 produced a localized frisbee label on all 71 sphere frames, and the dictionary maps frisbee to apple. The wrist camera showed the bottle and cup sideways. Offline scoring respects each model’s expected channel order; the online path uses the project’s raw image-buffer convention and requires depth. The task counts are not offline detection rates. No negative scenes, real objects or independent-room generalization were evaluated. [Predictions](revision_20261213/data/detector_predictions.json) · [Checkpoint hashes and class counts](revision_20261213/data/detector_summary.json).

## Project map

| Path | Role |
|---|---|
| `src/aliyun` | DashScope client, JSON task parsing and dispatch |
| `src/map_1` | Mapping/navigation assets |
| `src/nav_demo` | Navigation configuration and integrated simulator URDF |
| `src/xarm_description` | Robot descriptions and meshes |
| `src/xarm_gazebo` | Gazebo controllers and simulation configuration |
| `src/xarm_pick_place` | MoveIt pickup services and integration launch files |
| `src/yolo_detection` | RGB/depth perception and detection service |
| `revision_20261213/data/raw` | 180 navigation and 150 planning-service records |
| `revision_20261213` | Evidence audit, corrected figures and new execution records |

## Environment and reproduction

New experimental work uses **WSL Ubuntu + Miniconda environment `pytorch` + PyTorch**. The measured environment was Python 3.10.20, PyTorch 2.10.0+cu128, CUDA available on an RTX 5060, ROS Noetic and Gazebo 11. No Windows-native experimental results are substituted.

Clone the repository as a workspace; do not clone it over an existing workspace's `src` directory:

```bash
# In WSL; choose a new, empty destination.
git clone https://github.com/MyAloof/MM-ANC.git ~/MM-ANC
cd ~/MM-ANC
source /opt/ros/noetic/setup.bash
source ~/miniconda3/etc/profile.d/conda.sh
conda activate pytorch
```

To reproduce the **recorded-data analysis and plots** with NumPy, pandas, SciPy and Matplotlib installed in that environment:

```bash
python revision_20261213/scripts/audit_data.py
python revision_20261213/scripts/plot_revision.py
python revision_20261213/scripts/audit_series.py
python revision_20261213/scripts/audit_c2.py
python revision_20261213/scripts/audit_contact.py
# GitHub download only, skip extraction if paired120 is already present
python -m zipfile -e revision_20261213/data/paired120.zip revision_20261213/data
python revision_20261213/scripts/audit_paired.py
python revision_20261213/scripts/frame_index.py
# With local weights matching detector_summary.json and a CUDA device:
python revision_20261213/scripts/detector_check.py
# A new local parsing measurement, saved separately from the archived run:
python revision_20261213/scripts/replay_baseline.py
```

Source files and results have hashes in the manifest. Jitter in the figures changes display positions only. The published observations are not synthesized.

ROS dependencies are declared in the package manifests and normally resolved with `rosdep install --from-paths src --ignore-src -r -y`, followed by `catkin_make` and `source devel/setup.bash`. A clean clone/build and the integrated `ai_pick_nav.launch` have **not** passed a complete end-to-end reproduction in this revision: launch-argument consistency, controller tracking, movable scene objects and perception grounding still require validation. The launch file is an integration entry point, not a guarantee of a working full-stack benchmark. `rospy` comes from ROS Noetic; do not install it as an arbitrary PyPI dependency.

The recorded-data analysis and the local coordination experiment require no cloud credential. Keep credentials out of redistributed source and build files.

## Data availability

For the current paper see the [complete study index](revision_20261220/), including the new runs, code, recorded failures and checksums.

The [original CSVs](revision_20261213/data/raw/), [exclusions](revision_20261213/data/navigation_audit.csv), [paired planning matrix](revision_20261213/data/planner_paired_matrix.csv), [simulator world](revision_20261213/scripts/grasp_world.world), [robot model](src/nav_demo/urdf/gazebo_xarm.urdf.xacro), [controller settings](revision_20261213/scripts/effort_control.yaml) and [checksums](revision_20261213/data/evidence_manifest.json) document the evidence. The diagnostic robot was derived from the project model using [this script](revision_20261213/scripts/diagnostic_model.py).

The historical detector splits, hosted responses and original acquisition traces were not recovered. No archival DOI or submission release has been assigned. Dataset provenance is recorded in the command corpus. Consult the upstream projects for their respective terms.
