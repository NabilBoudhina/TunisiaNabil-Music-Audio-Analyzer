# TNMAA V0.9.4 — Optional Audio Source Separation

## Added
- Optional local Demucs integration for source separation.
- Supported model choices: `htdemucs`, `htdemucs_ft`, and `htdemucs_6s`.
- Source separation job records with source SHA-256, model, status, generated stem hashes, and provenance notes.
- Download endpoints for generated WAV stems.
- UI panel for checking Demucs availability, running separation, and reviewing prior jobs.
- Optional dependency file: `backend/requirements-separation.txt`.

## Research safeguards
- Demucs is not installed automatically and TNMAA will not download model weights; required checkpoints must already be cached locally.
- Only a fixed allowlist of model names is accepted; subprocess is invoked without a shell.
- Upload size is limited to 250 MB and execution time to 30 minutes.
- Generated stems are explicitly marked as estimated outputs, not ground-truth isolated recordings.
- Existing training and external-test datasets remain separate and unchanged.

## Limitations
- Separation requires the optional Demucs/PyTorch environment and suitable compute resources.
- `htdemucs_6s` may produce additional guitar and piano stems; other models may produce only vocals, drums, bass, and other.
- Stem quality depends on the source mix, model, and recording conditions. Bleed and artifacts must be reviewed.
- No scientific recognition-accuracy claim is made by this feature.
