# Audio Source Separation Protocol — TNMAA V0.9.4

## Purpose
Provide an optional, locally executed Demucs workflow that produces estimated audio stems for further listening, annotation, and exploratory analysis.

## Workflow
1. Check `/api/source-separation/status` to confirm whether Demucs is installed.
2. Install `backend/requirements-separation.txt` in the same Python environment only after checking PyTorch, Python, operating-system, and hardware compatibility.
3. Restart TNMAA and upload an audio file (maximum 250 MB).
4. Select one of the allowlisted models: `htdemucs`, `htdemucs_ft`, or `htdemucs_6s`.
5. Download the resulting WAV stems and listen for bleed, missing sources, transient smearing, and artifacts.
6. If a stem is used for a dataset annotation, record the separation model and source recording provenance in research notes. Human review remains mandatory.

## Interpretation
Demucs performs model-based source separation. A generated stem is an estimate of a source component within a mixture; it is not equivalent to an isolated microphone recording or a verified ground-truth source. A stem may contain leakage from other instruments or omit parts of its intended source.

## Data governance
- Source files and generated stems are stored locally under `data/source_separation/jobs/`.
- Each completed job records the original source SHA-256, selected model, timestamp, output stem filenames, sizes, and SHA-256 hashes.
- Job records do not modify the training dataset or external-test dataset.
- The optional dependency is not installed automatically; TNMAA does not download model weights; required checkpoints must already be cached locally.
- Only a fixed list of model names is accepted. No user-supplied command or shell string is executed.

## Research recommendations
- Prefer stems only for exploratory listening, segment discovery, and annotation assistance.
- Do not treat separated stems as ground truth for model evaluation.
- Evaluate annotation labels against the original mix and, where possible, trusted isolated stems or expert-confirmed sources.
- When reporting a study, state the model, version, settings, compute environment, source licensing, and known artifacts.
