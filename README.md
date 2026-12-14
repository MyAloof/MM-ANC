# MM-ANC: simulated mobile manipulation

This project combines language task coordination, autonomous navigation, YOLO perception and MoveIt manipulation in ROS/Gazebo. **All experimental work is simulation-only. No physical-robot results or historical experiment videos are available.**

## Manuscript and revision status

**Where the Contribution Is Decided: An Interface-Level Ablation of a Simulated Mobile Manipulation Stack**

Changjiang Jiang, Haotian Ma, Shuang Wang, Mingyu He, Zihan Zeng, Yutong Li, Jiahao Bai, Yifei Chen and Liaoyuan Zhu.

The manuscript is being revised for **Robotics (MDPI)**. This is an incomplete working revision, not an accepted or published article. No publication DOI, Zenodo DOI or `v1.0-submission` release has been assigned. The repository commit records this evidence audit; it is not a claim that all submission requirements have been met.

This README supersedes earlier unsupported claims about 47% GPU power savings, a verified 90% end-to-end success rate, and a completed seven-detector comparison.

## What the available records establish

The [revision audit package](revision_20261213/) contains the recovered navigation and planning CSVs, explicit exclusion masks, paired analysis, plotting source and a new scripted parsing baseline. Checksums and evidence limits are in [the audit manifest](revision_20261213/data/evidence_manifest.json).

### Navigation: 180 historical rows

Error is measured in the controller's **odometry frame**, not by independent world-frame metrology. `Ours_PID` is the historical label for the scheduled proportional controller; it does not imply active integral or derivative terms.

| Scenario | Logged condition | Retained n / 30 | Error, mean ± SD (cm) | d against TEB |
|---|---|---:|---:|---:|
| Open space | Baseline_TEB | 30 | 6.35 ± 2.11 | — |
| Open space | Ablation_OpenLoop | 28 | 8.37 ± 1.89 | — |
| Open space | Ours_PID | 30 | 0.78 ± 0.17 | 3.72 |
| Near obstacle | Baseline_TEB | 29 | 2.79 ± 1.50 | — |
| Near obstacle | Ablation_OpenLoop | 30 | 4.73 ± 2.81 | — |
| Near obstacle | Ours_PID | 26 | **0.80 ± 0.06** | **1.87** |

The retained sets require a disclosure: five groups match two-sided error-IQR filtering; near-obstacle Ours_PID uses the union of a lower-error fence and an upper-time fence. Its excluded trial IDs are **1, 7, 16, 24**; trial **22 is retained**. These are reconstructed historical masks, not a preregistered uniform rule. All 30 near-obstacle Ours_PID rows give **0.75035 ± 0.15041 cm**. [Figure 5](revision_20261213/figures/figure5.pdf) displays all 180 observations.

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

### Supplement 2A: parsing baseline only

The frozen deterministic parser was evaluated on ten newly specified Chinese commands and ten external English clauses adapted from [certafonso/gpsr-dataset](https://huggingface.co/datasets/certafonso/gpsr-dataset). Prefix restriction and slot replacement are recorded alongside original text and source IDs. This is not a verbatim full GPSR benchmark, and language is confounded with distribution shift.

| Split | Unique commands | Schema-valid calls | Exact-sequence calls | Correct unique commands |
|---|---:|---:|---:|---:|
| Specified Chinese | 10 | 30/30 | 30/30 | 10/10 |
| Adapted external English | 10 | 30/30 | 27/30 | 9/10 |

Three repeats per command are nested observations. Mean local parser latency was 5.30 ± 2.82 µs and 18.51 ± 43.49 µs, respectively; these are not robot execution times. Full inputs, outputs and timings are in [coordination_parse_trials.csv](revision_20261213/data/coordination_parse_trials.csv).

The actual cloud client requests **`qwen-plus`**, not a pinned Qwen-7B checkpoint. It specifies `result_format="message"` and omits temperature, top_p and max_tokens. Effective historical decoding settings, server quantization and checkpoint revision are unknown. The service check returned `Arrearage`; no valid LLM-on sample was obtained and that condition remains blocked. No cloud accuracy, paired model comparison, task completion rate, end-to-end cost or intervention count is estimated. **The intended 120-trial full-stack 2A experiment is incomplete.**

### Supplement 2B and detector evidence

No historical video or episode trace supports relabeling the claimed 50 end-to-end trials. New contact pilots used a freely movable 30 g object and pose logging, but joint-trajectory execution aborted before a validated lift-and-hold episode. These diagnostics are not 50 formal end-to-end trials. **Secure/Marginal/Fail counts remain unmeasured.** The [2B protocol and diagnostic record](revision_20261213/EXPERIMENT_2B.md) states the criteria and execution blocker.

The original detector-training split, augmentation, fine-tuning configuration, target-present denominator and per-frame predictions were not recovered. Available YOLO checkpoints are 80-class COCO models. Several legacy detector wrapper names also do not match their described architectures. The historical detector table, filtering-benefit claim and 47% power-saving claim are therefore withheld.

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
| `scripts/ablation_exp` | Historical experiment harnesses; audit caveats above apply |
| `revision_20261213` | Evidence audit, corrected plots and new baseline records |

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
# A new local parsing measurement, saved separately from the archived run:
python revision_20261213/scripts/replay_baseline.py
```

Source files and results have hashes in the manifest. Jitter in the figures changes display positions only. The published observations are not synthesized.

ROS dependencies are declared in the package manifests and normally resolved with `rosdep install --from-paths src --ignore-src -r -y`, followed by `catkin_make` and `source devel/setup.bash`. A clean clone/build and the integrated `ai_pick_nav.launch` have **not** passed a complete end-to-end reproduction in this revision: launch-argument consistency, controller tracking, movable scene objects and perception grounding still require validation. The launch file is an integration entry point, not a guarantee of a working full-stack benchmark. `rospy` comes from ROS Noetic; do not install it as an arbitrary PyPI dependency.

The language client should read credentials from `DASHSCOPE_API_KEY`. No credential is included in the audit package. A working service is required before the LLM-on arm can run; API billing errors must be recorded as service unavailability, not model mistakes.

## Data availability and citation

The revision package publishes two raw historical CSVs (180 navigation / 150 planning rows), derived masks and paired outcomes, frozen instructions, baseline outputs, prompt text, figure sources and PDF/SVG figures. Current project URDF/configuration files remain in their source directories; hashes identify the local snapshot inspected. They do not establish the unrecorded historical simulator configuration.

Missing historical detector and end-to-end data are not claimed to be released. A submission tag and archival DOI should be created only for a reviewed, complete release; neither is fabricated here. Cite the manuscript as an unpublished working draft if necessary, with the actual title and authors above. Do not cite it as a Robotica or Robotics publication.

The project [LICENSE](LICENSE) applies as stated there. External dataset terms are documented at the linked source; the adapted corpus retains its provenance. ROS, Gazebo, MoveIt, Ultralytics and Qwen/DashScope are upstream dependencies rather than authors of these experimental claims.
