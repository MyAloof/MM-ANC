# Local coordination experiment in Gazebo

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

## First stopping stage

| Condition | Stage | Attempts |
|---|---|---:|
| C1L | navigation | 3 |
| C1L | navigation_complete | 6 |
| C1L | no_target_pose | 44 |
| C1L | parse_error | 6 |
| C1L | timeout | 1 |
| C2 | navigation | 3 |
| C2 | navigation_complete | 6 |
| C2 | no_target_pose | 47 |
| C2 | parse_error | 3 |
| C2 | timeout | 1 |

Parse errors include incorrect action targets (6 C1L and 0 C2 attempts). Invalid resets numbered 0. There were 0 interruption files. Only the 91 attempts reaching camera acquisition have RGB images. They are excluded from the earlier 98-frame comparison.

## Reproduce

Use WSL Ubuntu with Miniconda environment pytorch. Unpack data/paired120.zip from GitHub into data/ to create data/paired120/. The local copy already contains this folder. Run `python revision_20261213/scripts/audit_paired.py` from the catkin root with NumPy and SciPy. The [protocol](PAIRED_PROTOCOL.md) gives the analysis rules. See [the corpus](data/coordination_instructions.json) and [exact prompt](data/system_prompt.txt).

For a new run, use the diagnostic ROS, navigation and contact services from [the simulation setup](EXPERIMENT_2B.md). The scripts target /mnt/d/linux_program/catkin_ws. Adapt local paths in a separate workspace. Keep the archived experiment intact.

Use both q4_0 shards from [Qwen2.5-7B-Instruct-GGUF](https://www.modelscope.cn/models/Qwen/Qwen2.5-7B-Instruct-GGUF) and tokenizer.json and tokenizer_config.json from [Qwen2.5-7B-Instruct](https://www.modelscope.cn/models/Qwen/Qwen2.5-7B-Instruct). Place all four files in QWEN_DIR. The loader verifies the SHA-256 values in local_qwen.py. No cloud account is needed. Use PyTorch 2.10.0+cu128, Triton 3.6.0, gguf 0.19.0, tokenizers 0.23.3 and Jinja2. The GPU was an RTX 5060. The PyTorch/Triton implementation uses Q4_0 linear layers and an FP16 output matrix. Unpacking and vector reductions are checked against gguf on numeric inputs before model loading.

```bash
source ~/miniconda3/etc/profile.d/conda.sh
conda activate pytorch
export QWEN_DIR="$HOME/models/qwen25-7b-q4"
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 TOKENIZERS_PARALLELISM=false
D=revision_20261213/scripts
bash "$D/ros_python.sh" "$D/run_paired.py" independent_rerun
```

Warm-up is excluded. No retries are allowed after a valid start. Scheduling and controller trajectories may change on rerun. The short waypoints, single geometry proxy and expected-sequence dispatch gate limit inference to this setup.
