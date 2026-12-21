# Offline Qwen reviewer experiment

The CLI uses Ollama. This optional experiment runs separately in PyTorch. It trains a small [PEFT adapter](https://huggingface.co/docs/peft/developer_guides/quantization) for one decision. Given a question, answer and quotes, should the reviewer accept the answer?

## What changes

The [4-bit Qwen2.5 7B Instruct checkpoint](https://huggingface.co/unsloth/Qwen2.5-7B-Instruct-bnb-4bit) stays frozen. Rank-8 LoRA matrices modify query and value projections in the last eight layers. We use NF4 with double quantization and BF16 computation. The script supplies the JSON prefix `{"supported":` and compares the next-token logits for `false` and `true`. Cross-entropy over those two choices updates only the adapter. This measures classification with a fixed prompt. It does not evaluate free-form generation, retrieval, citation selection or Ollama's constrained decoding.

[Synthetic data](examples.py) contains 20 training pairs and 12 separate evaluation pairs. Each has one acceptable answer and one flawed answer to the same question. Some flaws are omissions, others are contradictions or changes in scope. The original 30 RAG cases, development probes and personal notes are excluded. The script uses two epochs of ten batches of four examples, seed 51, AdamW at 0.0001 and gradient clipping at 1. The held-out examples are scored before training, after training and after reloading the saved adapter. They never drive gradients or checkpoint selection.

## Reproduce on a CUDA GPU with BF16 support

Run from the repository root in PowerShell. Reserve the GPU for this experiment and finish any Ollama calls first. Use a separate Python 3.11 environment to keep the application and CI lightweight.

```powershell
python -m uv venv --python 3.11 .local/training
$python = ".local/training/Scripts/python.exe"
python -m uv pip install --python $python --index-url https://download.pytorch.org/whl/cu130 torch==2.14.1+cu130
python -m uv pip install --python $python transformers==5.27.1 peft==0.22.0 accelerate==1.16.0 bitsandbytes==0.51.0 safetensors==0.8.0 huggingface-hub==2.8.0
```

Download the pinned snapshot once into an empty directory. The weights alone are about 5.55 GB. Verify the weight file before loading.

```powershell
.local/training/Scripts/hf.exe download unsloth/Qwen2.5-7B-Instruct-bnb-4bit config.json generation_config.json tokenizer_config.json tokenizer.json added_tokens.json special_tokens_map.json merges.txt vocab.json model.safetensors --revision bdd404162d94997f390efbfa660eb3f21cbbc81d --local-dir .local/qwen-4bit
$hash = (Get-FileHash .local/qwen-4bit/model.safetensors -Algorithm SHA256).Hash
if ($hash -ne "99b85155b7bb40344d8c3938c8ec1147b27028804bca5d2e5559cb8e6533747d") { throw "Unexpected checkpoint" }
```

Train offline. Use a new number for each run to preserve previous results. All weights, metrics and environment files stay under ignored `.local/`.

```powershell
$env:HF_HUB_OFFLINE = "1"
$env:HF_HUB_DISABLE_TELEMETRY = "1"
.local/training/Scripts/python.exe -u -m training.train --run 1
Get-Content .local/review-adapter-1/metrics.json
```

Check both valid and invalid approvals. A reviewer that approves everything would accept every correct answer and every error. Compare results only within this experiment. GPU kernels and package versions can affect scores.

## Local result on 2026-12-21

The RTX 3060 run trained 720,896 parameters. Peak tensor allocation was 6,272 MiB. Mean training loss fell from 0.61104 to 0.47659 across the two epochs.

| Held-out examples | Valid approved | Invalid approved | Correct decisions | Mean loss |
| --- | ---: | ---: | ---: | ---: |
| Frozen model | 10/12 | 1/12 | 21/24 | 0.45261 |
| Trained adapter | 10/12 | 1/12 | 21/24 | 0.35251 |
| Reloaded adapter | 10/12 | 1/12 | 21/24 | 0.35251 |

Loss reflects how much probability the model assigns to the expected label. A change in those probabilities can lower loss while leaving the total number of correct decisions unchanged. The sample is small and includes an invalid approval after training. Keep the adapter experimental. It is separate from the Ollama model used in the [paired RAG evaluation](../evaluation/README.md).
