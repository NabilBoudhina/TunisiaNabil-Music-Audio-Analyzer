# TNMAA V1.6.1 — Measurement Validation and Workflow Clarification

## Validation policy
- No commercial metering plug-in is required, integrated or treated as the project's reference standard.
- Independent audio-meter validation is defined separately from the frozen external instrument-classification test.
- FFmpeg's EBU R128 `ebur128` filter is documented as an open-source independent reference for Integrated Loudness, LRA and peak-related measurements.
- The validation protocol requires identical source files, native sample-rate preservation, SHA-256 provenance, version recording and transparent metric differences.
- The external instrument-classification test must not be described as validation of audio loudness or peak measurements.

## Workflow
1. Audio ingestion and source provenance.
2. Acoustic measurements.
3. Musical analysis.
4. Independent validation: audio-meter agreement and, separately, external model evaluation where applicable.
5. YouTube data and algorithmic analysis.
6. Integrated research report.

## Limitations
The protocol does not claim that FFmpeg validates spectral, stereo, rhythm, melody, maqam, harmony or arrangement analyses. Those require separate reference data and domain-specific validation.


## Batch upload capacity alignment
- The batch upload API and browser selection limit are aligned at 28 audio files per selection.
- Per-file upload limit remains 20 MiB and the combined API batch limit remains 120 MiB.
- The browser checks count and size limits before starting the sequential analysis queue.
- Processing remains sequential in the browser and serialized for memory-intensive analysis; the change does not increase concurrent audio-analysis jobs.
