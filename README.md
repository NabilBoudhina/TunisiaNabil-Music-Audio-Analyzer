# TunisiaNabil Music Audio Analyzer v1.6.1 — Audio, Musicology & YouTube Research

Research-oriented local web application for analyzing and comparing music files. This release continues the v0.2 codebase and retains the original core analysis, SQLite history and Excel export while adding advanced feature extraction and comparison.

## Features
- MP3, WAV, FLAC, OGG and M4A upload; batch analysis up to 28 files per selection (20 MiB per file; 120 MiB combined upload cap).
- Core v0.2: sample peak, 16x polyphase true-peak estimate, RMS, crest factor, integrated LUFS, EBU Tech 3342-style LRA, Welch frequency-band energy, spectral centroid/bandwidth/rolloff/flatness and stereo correlation/Mid-Side indicators.
- Advanced: harmonic CQT chroma, indicative major/minor key profile, Tonnetz, beat tracking, half/double tempo candidates, onset count/density, tempogram summary, spectral contrast, MFCC summaries, HPSS energy indicators and candidate structural novelty boundaries.
- Reference vs experimental comparison with per-domain descriptive cosine similarity and raw/symmetric metric differences.
- SQLite analysis library, user section-label annotation API, Excel export with core/frequency/advanced sheets.
- Arabic, French and English interface; PWA shell.
- v0.5.0 exploratory musicology: 24-division quarter-tone pitch-class profile and transparent maqam-template candidate ranking (Rast, Bayati, Hijaz, Saba, Nahawand, Kurd, Ajam, Sikah).
- v0.5.1 phrase-level analysis: pYIN contour from an isolated vocal/lead stem, overlapping quarter-tone pitch-class profiles and candidate window-to-window profile shifts (not confirmed modulation).
- v0.5.2 melodic research: note-event interval analysis, exploratory jins-shape candidates and transposition-invariant interval DTW comparison.
- v0.6.0 intelligent music analysis: exploratory major/minor triad-template ranking over harmonic CQT chroma, inter-onset/beat-phase rhythm descriptors, windowed timbre descriptors (MFCC and spectral measures), and rule-based ornamentation candidate screening from isolated monophonic note events.
- v0.8.2 model interpretability: held-out permutation feature importance for the three instrument-classification baselines, with deterministic shuffles and trilingual result summaries.
- v0.8.3 importance stability diagnostics: repeat-level mean permutation drops, positive-repeat fraction, mean feature rank and rank dispersion across the same grouped holdout repeats. These are split-sensitivity descriptors, not confidence intervals.
- v0.9.0 external validation: a separate external-test annotation table and review workflow, source-hash overlap blocking, frozen fixed external evaluation of the three baseline classifiers, per-recording predictions, and an auditable run history. External annotations are never joined into the training dataset.
- v0.9.9 musical evolution dashboard: year-indexed series from linked reference analyses, OLS slope and Pearson r when at least three distinct reference years are measured, separate experimental observations, and long-format CSV export. Missing values are not interpolated.
- v1.1.0 YouTube Studio CSV snapshots and descriptive associations with linked audio analyses.
- v1.2.0 paid YouTube campaign daily imports, isolated from Studio snapshots, with explicit pre/during/post comparisons, aggregate CTR/CPV/CPC, currency guards and CSV export.
- v1.3.0 traffic-source-level comparison of paid advertising, recognized YouTube organic sources, other non-paid sources and unknown labels; same-video/date matching with Google Ads campaign exports.
- v1.4.0 researcher-supplied YouTube audience-retention curve points, descriptive curve statistics, local drop/rise flags, optional manually labelled music sections and CSV exports; no viewer-level actions or causal interpretation are inferred.

## Windows setup
1. Install Python 3.10–3.12 (recommended; audio dependencies may not yet support every newest Python release).
2. Extract the ZIP.
3. Open a terminal in the project folder:

```powershell
py -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r backend/requirements.txt
uvicorn backend.main:app --host 127.0.0.1 --port 8000
```
4. Open http://127.0.0.1:8000

For LAN access, use `--host 0.0.0.0` and connect only on a trusted private network. The app is local-first; it does not deploy itself to a public cloud host.

## API
- `GET /api/health`
- `POST /api/analyze` (multipart `file`, optional `advanced=true`; adds exploratory `musicology` output when available)
- `POST /api/musicology/phrase-analysis` (multipart `file`; optional query parameters `window_s` and `hop_s`; requires isolated lead/vocal stem)
- `POST /api/musicology/maqam-profile` (multipart `file`; returns quarter-tone pitch-class profile and ranked maqam-template candidates)
- `POST /api/intelligence/analyze` (multipart `file`; returns harmony candidates, rhythm descriptors and windowed timbre features)
- `POST /api/intelligence/ornamentation` (multipart `file`; runs pYIN and screens isolated-stem note events for ornament-like candidates)
- `POST /api/dataset/timbre-annotations` (multipart `file`, `start_s`, `end_s`, `instrument_family`, optional label/annotator/source/notes; stores human-labelled segment features)
- `GET /api/dataset/timbre-annotations` and `GET /api/dataset/timbre-annotations.csv`
- `GET /api/dataset/instrument-readiness` (distinct-recording coverage and blockers)
- `POST /api/dataset/instrument-baseline-evaluation` (grouped holdout nearest-centroid baseline; HTTP 409 when insufficient data)
- `POST /api/dataset/instrument-model-comparison?repeats=10` (compares three baseline classifiers and reports held-out permutation feature importance)
- `POST /api/analyze-batch` (multipart repeated `files`)
- `GET /api/analyses`, `GET /api/analyses/{id}`
- `POST /api/compare` JSON: `{"reference_id":1,"experimental_id":2}`
- `PATCH /api/analyses/{id}/annotations` JSON: `{"sections":[{"label":"Chorus","start_seconds":30,"end_seconds":55}]}`
- `GET /api/benchmarks/{set_id}/evolution` and `GET /api/benchmarks/{set_id}/evolution.csv` (descriptive reference-only year trends; experimental tracks remain separate)
- `POST /api/youtube-ads/import-csv`, `GET /api/youtube-ads/campaigns`
- `POST /api/youtube-ads/campaigns/{campaign_id}/phase-report` with explicit non-overlapping `pre`, `during`, `post` date ranges
- `GET /api/youtube-ads/campaigns/{campaign_id}/daily.csv`
- `GET /api/export.xlsx`

## Independent audio measurement validation

The project documents a reproducible comparison protocol using FFmpeg's open-source EBU R128 `ebur128` filter as an independent reference for Integrated Loudness, LRA and peak-related measurements. It requires identical source files, native sample-rate preservation, SHA-256 provenance and version recording. This is separate from the frozen external instrument-classification test. See `docs/INDEPENDENT_AUDIO_MEASUREMENT_VALIDATION_V1_6_1.md`.

## Scientific interpretation and limitations
- Measurements are descriptive, not ratings of artistic quality.
- 16x polyphase true peak is a high-resolution estimate, not a claim of bit-exact certification; results can differ from other implementations and codec-dependent inter-sample peaks.
- LRA is calculated using the project's EBU Tech 3342-style short-term loudness, gating and percentile procedure; independent validation and documented limitations remain necessary.
- Frequency-band energy is relative spectral energy, not an EQ curve.
- Key estimate uses 12-tone major/minor templates. Tunisian maqam/modal, microtonal, modulating or densely arranged music may not fit these templates; verify by ear and score/transcription.
- BPM can be half/double time. Verify the beat grid.
- Structural boundaries are novelty candidates only. They are not automatic Intro/Verse/Chorus labels. Add and verify formal labels manually.
- HPSS and onset density are arrangement/activity proxies, not instrument recognition.
- v0.6.0 chord candidates use simple 12-tone major/minor triad templates; they do not model inversions, extensions, modal harmony, quarter-tone harmony or maqam grammar. Scores are similarities, not probabilities.
- v0.6.0 timbre descriptors do not identify instruments. Reliable instrument recognition requires a trained, labeled and independently validated model.
- v0.6.0 ornamentation outputs are rule-based candidates from pYIN-derived note events; they are not authoritative labels for trill, mordent, melisma, grace note or regional ornament terminology.
- Rhythm intelligence describes onset intervals and beat phase; it does not yet classify named Tunisian/Maghrebi rhythmic cycles.
- v0.6.2 timbre dataset labels are human supplied. Feature vectors are not instrument predictions or probabilities; recording conditions and overlapping sources can strongly alter them.
- v0.7.0 baseline metrics are exploratory and based on a single deterministic grouped holdout. Segments from the same source recording are kept on one side of the split. Use repeated grouped cross-validation and an external test set before making scientific claims; the baseline produces no calibrated probabilities.
- v0.7.0 adds dataset-readiness diagnostics and a standardized nearest-centroid baseline evaluated with source-recording-grouped holdout; this is not a pretrained or production instrument recognizer.
- Compressor ratio, threshold, attack and release cannot be reconstructed from a mastered stereo mix. Dynamic metrics are indirect indicators only.
- Comparison similarity is a transparent descriptive cosine calculation on raw selected metrics. It is not perceptual similarity, causal attribution or validated scientific proof of influence. Review raw differences, methods and listening evidence.
- Audio files are processed locally by the app and are not uploaded to an external service by this code. Protect the computer and database because they may contain unpublished music.

## Data compatibility
The existing SQLite `data/analysis.sqlite3` database schema is retained. The app reads existing v0.2 rows; new v0.3 analyses add advanced fields inside the result JSON without requiring a schema migration. Back up the `data` folder before replacing an existing installation.


## Research Comparison Studio

The interface includes a case-study framework for the user's 2020–2025 Tunisian track sample: five reference tracks (Araboush, Ya Hasra fi al-Mawdoo, Le Dem, Ghariba, Souk) and the experimental track Barrani (Nabil Boudhina). The displayed influence map records the producer's declared influences and is explicitly separate from measured audio similarity. The comparison tool still requires the audio files to be analyzed and saved before numerical comparison.

## Visual Comparison Dashboard update
- The default interface language is Arabic; French and English remain available.
- Select multiple reference analyses at once and choose one experimental analysis. When a filename contains Barrani/برّاني, the interface proposes it as the experimental track and preselects the other saved analyses as references.
- Results are displayed as domain score cards with visual bars for dynamics, frequency, rhythm, stereo and tonal-profile (Chroma) comparison. Detailed metric differences are tucked into expandable sections instead of large tables.
- The dashboard can compare only analyses already present in the local SQLite library. Run analyses for all six tracks first.
- Scores remain descriptive exploratory indices, not validated perceptual similarity measures or proof of influence. Chroma similarity is a tonal-profile proxy, not melodic contour similarity.

## Influence Profile Dashboard (incremental update)

The comparison dashboard now adds an **Influence Profile** for each selected reference against the experimental track. It visualizes three separate descriptive axes:

- **Tonal profile (Chroma):** cosine similarity between 12-bin pitch-class energy profiles. This is not melodic transcription or proof of melodic borrowing.
- **Rhythmic agreement:** the existing descriptive agreement index based on estimated BPM only; tempo half/double-time ambiguity should be checked by listening.
- **Mix / mastering indicators:** equal-weight mean of the existing dynamics, frequency-spectrum, and stereo descriptive indices. It is not a mastering-quality score and does not recover compressor settings.

The dashboard also displays the producer-declared influence map separately from measured feature comparisons. Declared influence is testimony/context; measured similarity is descriptive evidence. Neither should be substituted for the other.

### Update in this package
- Added visual Influence Profile with three axes for every selected reference.
- Added separate display of declared melodic, rhythmic, and mix/mastering references.
- Added methodology notes directly in the UI to prevent interpreting Chroma as melody similarity or descriptive indices as causal evidence.

The analysis backend and existing v0.2 core metrics, history, and Excel export remain in place.


## Evolution Timeline (incremental update)
- Adds a chronological visual timeline for the five reference tracks (2020–2024) and the experimental Barrani track (2025).
- Selectable measured variables: estimated tempo (BPM), integrated loudness (LUFS), spectral centroid (Hz), and sub-bass relative energy (%).
- Timeline values are read from analyses already stored in the local SQLite library. Missing analysis values are shown as unavailable, never fabricated.
- Reference tracks are connected as a chronological reference series; Barrani is shown as a separate experimental marker and is intentionally not connected to the reference trend line.
- The timeline does not claim that the five references represent a statistically valid population or that chronology alone demonstrates stylistic evolution. It is a descriptive view of this selected sample.
- Analyze the six audio files first. Filenames should include recognizable titles (Araboush/3arbouch, Ya Hasra, Le Dem, Ghariba, Souk, Barrani/برّاني) for automatic matching.


## Musical Fingerprint (added)
The comparison dashboard now includes seven descriptive features per reference/experimental pair: estimated tempo, normalized Chroma entropy, low-end energy share (Sub-Bass + Bass), crest factor, Side/Mid level, percussive-to-harmonic level, and mean spectral contrast. Paired bars are scaled to the larger absolute value within each pair only. They are visualization aids, not similarity or quality scores. Raw values and units remain visible. Chroma entropy is a pitch-class distribution descriptor, not melodic transcription.


## Comparative Results — independent rankings
- Adds three independent rankings of reference tracks against the selected experimental track: tonal/Chroma profile, rhythm/BPM agreement, and production/mix indicators.
- No single overall score is computed. Production is an equal-weight mean of the existing dynamics, spectral and stereo descriptive indices.
- Only available measurements are ranked. Missing measurements are excluded rather than imputed.
- Rankings are exploratory descriptions, not perceptual validation, proof of influence, or artistic-quality ratings.


## Comparative ranking methodology update
- Tonal-profile index: maximum Pearson correlation over all 12 circular shifts of the 12-bin normalized Chroma profile, mapped from [-1, 1] to [0, 100]. This is pitch-class distribution similarity, not melodic transcription or proof of influence.
- Rhythm index: octave-aware tempo proximity (50%), onset density (30%), and mean tempogram (20%). This is an exploratory pairwise index and requires listening/beat-grid verification.
- Production index in the dashboard: equal-weight mean of dynamics, frequency-spectrum and stereo pairwise indices. Inspect raw metric differences; scores are not perceptual similarity or quality ratings.
- Reanalyze the six source audio files after upgrading so the database contains the current feature outputs.


## v0.3.1 — Melody & Rhythm research module
- Adds CENS chroma profile and one-second tonal-sequence summaries from the HPSS harmonic component.
- Adds transposition-tolerant chroma-profile correlation and DTW sequence cost in reference comparisons.
- Adds percussive-component onset density, tempogram candidate peaks, beat-track BPM with half/double values, beat-interval CV, and 16-bin beat-phase distribution.
- Comparison results keep melodic/tonal and rhythmic descriptors separate; no single overall score is inferred.
- Important: chroma is pitch-class energy, not melody transcription. Full-mix melody contour and vocal-line similarity require source separation and human verification. Beat tracking may choose competing, half-time, or double-time pulses.


## v0.3.2 — Vocal Melody Lab

A new Vocal Melody Lab endpoint and browser panel accept an already isolated lead-vocal stem and estimate its predominant fundamental-frequency contour with `librosa.pyin`. The output includes a downsampled F0 contour, voiced-frame percentage, pitch range, approximate note events, and CSV export.

### Recommended workflow
1. Separate the vocal stem using Demucs or Ultimate Vocal Remover (UVR).
2. Upload the resulting `vocals.wav` (or supported audio file) in Vocal Melody Lab.
3. Inspect the F0 contour and note events; export the contour CSV for further analysis.

Optional local separation with Demucs (model weights are downloaded on first run):
```bash
python -m pip install -U demucs
python -m demucs --two-stems=vocals -n htdemucs "song.mp3"
```
The separated vocal file is typically written to `separated/htdemucs/<track-name>/vocals.wav`. Demucs is optional and is not installed as a core dependency.

### Scientific limitations
- pYIN is applied to a predominantly monophonic, isolated vocal stem, not the dense stereo mix.
- Source-separation leakage, backing vocals, doubles, melisma, distortion, breathy phonation and octave errors can affect estimates.
- The estimated F0 contour is not a complete score transcription and does not establish melodic quotation or influence. Manual listening and correction remain necessary.
- A full-mix pYIN test on the supplied Barrani and Ya Hasra MP3s did not produce enough confident voiced frames to support vocal-melody conclusions; therefore no vocal pitch results are claimed for those full mixes.


## v0.3.3 — Interface & Visualization Upgrade
- Adds responsive individual-analysis visual cards for relative frequency-band energy and dynamics/loudness measurements.
- Keeps raw frequency-band values visible below the chart; visual bar lengths are normalized within the displayed chart and do not represent quality scores.
- Adds responsive layout behavior for smaller screens and accessible chart labels.
- No backend analysis algorithms, API routes, database schema, Vocal Melody Lab workflow, comparison methodology, or Excel export behavior were changed.


## v0.4.0 — Hybrid Core Architecture (foundation release)

This release establishes the first modular foundation for the planned Windows/macOS + Web product:
- Adds `engine.audio_engine` as a stable, UI-independent facade for core audio analysis, advanced analysis, vocal-stem analysis and descriptive comparison. It delegates to the existing v0.3.x algorithms; formulas and metric behavior are not changed.
- Adds `core.config` for centralized paths and runtime settings. The default SQLite database remains `data/analysis.sqlite3`; `TNMAA_DATA_DIR` and `TNMAA_DATABASE_PATH` can override its location.
- Adds `core.database` as a non-destructive database initialization/connection boundary. Existing `analyses` table structure and stored JSON are retained.
- Adds an optional cross-platform native Desktop shell using pywebview. It hosts the same local FastAPI + frontend app; it does not add cloud upload or cloud synchronization.
- Retains the existing browser edition, API routes, frontend, analysis modules, database and exports.

### Desktop launch (optional)
From the `app` directory, install the normal backend requirements, then install the optional desktop dependency:

```bash
python -m pip install -r backend/requirements.txt
python -m pip install -r desktop/requirements.txt
python -m desktop.launcher
```

The native window uses `http://127.0.0.1:8765` locally. The browser edition remains available with the existing Uvicorn command on port 8000.

### Compatibility and scope
- This is an architecture foundation, not yet a hosted cloud platform. Accounts, remote storage, collaboration and sync are future work.
- Existing API routes continue calling the established v0.3.x functions in this compatibility release. New Desktop/Web clients can use the engine facade; API migration will be incremental and regression-tested.
- Arabic, French and English interface resources are retained unchanged.
- Back up `data/analysis.sqlite3` before replacing an existing installation, as a standard precaution.


## v0.4.1 — Music Project Management & Research Sessions

This incremental release adds a local-first research workflow while retaining the v0.4.0 analysis engine, frontend modules, API behavior, SQLite `analyses` table and stored analysis JSON.

### Project management
- Create, list, inspect, rename and delete research projects.
- Add existing analysis records to a project and remove project links without deleting the source analysis.
- Project overview reports linked analysis and session counts.

### Analysis sessions
- Save a named research session under a project with purpose, methodological notes and a snapshot of selected analysis IDs.
- Reopen session metadata and the linked analysis records.
- Update session title, purpose and notes through the API.

### Benchmark manager
- Seeds the documented 2020–2025 case-study sample once: Araboush (2020), Ya Hasra fi al-Mawdoo (2021), Le Dem (2022), Ghariba (2023), Souk (2024), and Barrani (2025).
- Distinguishes five reference tracks from the experimental Barrani track.
- Allows each benchmark track to be linked to an actual saved analysis. No audio measurements or analysis records are fabricated by seeding the benchmark.

### New API routes
- `GET/POST /api/projects`, `GET/PATCH/DELETE /api/projects/{project_id}`
- `POST/DELETE /api/projects/{project_id}/analyses` (delete uses `/.../{analysis_id}`)
- `GET/POST /api/sessions`, `GET/PATCH /api/sessions/{session_id}`
- `GET /api/benchmarks`, `POST /api/benchmark-tracks/{track_id}/link-analysis`

### Database compatibility and safety
- New tables are created additively: `projects`, `project_analyses`, `analysis_sessions`, `benchmark_sets`, and `benchmark_tracks`.
- The legacy `analyses` table and its JSON payloads are not altered. Existing analysis files remain in the analysis library when a project is deleted; only project links and sessions are removed.
- All data remains local in SQLite. Cloud synchronization, user accounts and multi-user collaboration are not part of this release.
- Back up the `data` folder before upgrading, as standard practice.

### Verification
- Python modules compile successfully.
- Frontend JavaScript passes Node syntax validation.
- API CRUD checks passed for project creation, analysis linking, session creation/retrieval, benchmark linking and project deletion preserving source analyses.
- Cross-platform packaging and full Windows/macOS GUI smoke tests remain to be performed on target machines.


## v0.4.2 — Academic Reports & Research Data

This release adds research reporting and structured exports while preserving the v0.4.1 project/session/benchmark schema and the existing audio-analysis result records.

- `GET /api/reports/analysis/{analysis_id}.pdf?lang=en|fr|ar` generates a PDF report from one stored analysis.
- `GET /api/reports/project/{project_id}.pdf?lang=en|fr|ar` generates a project report containing linked analyses, selected measured metrics, saved research sessions, and benchmark tracks only when those tracks are linked to analyses in the project.
- `GET /api/export.csv` exports all saved analyses in long format; `GET /api/export.csv?project_id=ID` exports only analyses linked to one project.
- `GET /api/benchmarks/{set_id}/evolution` and `GET /api/benchmarks/{set_id}/evolution.csv` (descriptive reference-only year trends; experimental tracks remain separate)
- `POST /api/youtube-ads/import-csv`, `GET /api/youtube-ads/campaigns`
- `POST /api/youtube-ads/campaigns/{campaign_id}/phase-report` with explicit non-overlapping `pre`, `during`, `post` date ranges
- `GET /api/youtube-ads/campaigns/{campaign_id}/daily.csv`
- `GET /api/export.xlsx` retains the original Core Analysis, Frequency Bands and Advanced Features sheets and adds Research Projects, Research Sessions and Benchmark Dataset sheets.
- The UI exposes project PDF, project CSV, workbook and individual-analysis PDF downloads.
- PDF labels support English, French and Arabic. Arabic shaping uses `arabic-reshaper` and `python-bidi`; Noto Sans Unicode and Arabic font files are bundled so the PDF output does not depend on system fonts.

### Research integrity
- Reports use only stored analysis results and saved project/session metadata. Missing measurements remain missing.
- CSV is a long-format data export; the interpretation column reminds users to consult the method notes rather than treating every feature as a standardized measurement.
- PDF reports explicitly describe estimates and descriptive indicators as such. They do not infer artistic quality, causal influence, or missing measurement values.
- No destructive database migration was introduced. Existing analysis rows and project/session/benchmark tables are preserved.

### v0.4.2 dependencies

Added `reportlab` for PDF generation, plus `arabic-reshaper` and `python-bidi` for Arabic PDF text shaping.


## v0.4.3 — Statistical Analysis & Research Intelligence
- Run descriptive statistics on analyses attached to a research project or on an explicitly selected list of analysis IDs.
- Report N, mean, sample standard deviation, median, quartiles, minimum and maximum for numeric scalar features shared by all selected analyses.
- Provide Pearson and Spearman correlation matrices with exploratory p-values. P-values are not adjusted for multiple comparisons.
- Provide standardized PCA using z-scores and SVD, including explained variance, component loadings and per-analysis scores.
- Provide exploratory hierarchical clustering using Ward linkage and Euclidean distance on standardized features.
- The trilingual project workspace includes a statistical analysis panel. Full method notes: `docs/STATISTICAL_METHODS_V0_4_3.md`. API: `POST /api/statistics/analyze` with either `{"project_id": 1}` or `{"analysis_ids": [1, 2, 3]}`. An optional `metrics` list can restrict the analysis to selected common numeric fields.
- Only numeric scalar features common to all selected analyses are included. No missing values are imputed. Identifiers, sample rate, channel count and duration are excluded from the default feature matrix.
- These methods are exploratory. Correlation is not causation; PCA/clustering do not establish musical influence or perceptual similarity. Small sample sizes limit inference.


## v0.5.0 — Advanced Musicology Foundations
- Adds an exploratory quarter-tone-sensitive pitch-class profile using a 24-bins-per-octave CQT representation.
- Ranks simplified templates for Rast, Bayati, Hijaz, Saba, Nahawand, Kurd, Ajam and Sikah across 24 tonic alignments.
- Displays the top candidate alignments and 24-bin profile in the analysis results interface.
- Full method and limitations: `docs/MUSICOLOGY_METHODS_V0_5_0.md`; change log: `CHANGELOG_V0_5_0.md`.
- Important: template similarity is not a probability or definitive maqam identification. The module does not yet perform melody transcription, jins segmentation, modulation tracking, or trained AI classification. Expert listening and transcription remain necessary.


## v0.5.1 — Melodic contour and windowed modal research
- The Vocal Melody Lab now includes a second action for phrase-level modal-profile analysis.
- The new endpoint reuses pYIN contour estimates from a separated lead stem and calculates overlapping 24-bin pitch-class profiles.
- Candidate template changes across adjacent windows are exploratory flags only; they are not verified maqam modulation or jins detection.
- Method and limitations: `docs/MUSICOLOGY_METHODS_V0_5_0.md`; change log: `CHANGELOG_V0_5_1.md`.


## V0.5.2 — Jins, intervals and melodic contour comparison

This release adds two research endpoints based on the existing isolated-stem pYIN note-event extractor:

- `POST /api/musicology/melodic-detail` — returns successive note intervals and sliding-window simplified jins-shape candidates.
- `POST /api/musicology/compare-melodies` — accepts `reference_file` and `comparison_file` isolated stems and compares normalized interval sequences with dynamic time warping (DTW).

The web interface includes controls for both workflows. Use isolated, predominantly monophonic stems. Jins templates are simplified candidates, and the current integer-MIDI note events are semitone-quantized; quarter-tone intonation is not reliably resolved. DTW similarity is not evidence of borrowing, copying, plagiarism, authorship or influence. See `docs/MUSICOLOGY_METHODS_V0_5_0.md` and `CHANGELOG_V0_5_2.md`.


## v0.6.0 — Intelligent Music Analysis
- Added `backend/intelligent_music.py` as an isolated, testable module.
- Added harmony candidate ranking from harmonic CQT chroma using major/minor triad templates, with segment timeline and explicit limits.
- Added rhythm descriptors: onset density, inter-onset interval distribution/variability and 8-bin beat-phase histogram.
- Added windowed timbre descriptors: spectral centroid, rolloff, flatness, zero-crossing rate and MFCC means. These are not instrument labels.
- Added isolated-stem ornamentation candidate screening for short grace-note-like events, rapid alternation and rapid stepwise runs.
- Added API endpoints `/api/intelligence/analyze` and `/api/intelligence/ornamentation` and a trilingual-ready workspace section.
- No new database schema is required; all legacy analysis/project/session data remain intact.


## V0.6.1 — Rhythmic Pattern Lab

The V0.6.1 workspace adds a user-configurable beat grid (assumed beats per bar and subdivisions per beat), a normalized onset-grid profile, offbeat-onset ratio, and optional comparison with a researcher-entered numeric reference pattern. The API route is `POST /api/intelligence/rhythm-pattern`. The reference pattern must contain exactly `beats_per_bar × subdivisions` non-negative comma-separated weights.

This feature does not classify named Tunisian/Arabic/Maghrebi rhythmic cycles. Meter is a user assumption; beat tracking and downbeat phase can be wrong. Similarity is a descriptive cosine score against the supplied pattern, not a probability or cultural-style label. See `docs/RHYTHMIC_PATTERN_METHODS_V0_6_1.md`.


## v0.7.0 Instrument Recognition Research Lab

The new panel reports whether the human-labelled timbre dataset has enough distinct source recordings per family to run a baseline. If it does, it evaluates a standardized nearest-centroid baseline after aggregating segments by source-file SHA-256 and splitting by source recording. This prevents segments from the same recording appearing in both train and test. The application does not yet provide a pretrained instrument-recognition model. See `docs/INSTRUMENT_ML_METHODS_V0_7_0.md` for the method and limitations.


## V0.7.1 — Dataset Governance & Annotation Quality Assurance

This release adds a human-review workflow for instrument/timbre annotations and a dataset quality audit. Reviewers can mark records pending, accepted, or rejected, with reviewer identity and a note. The audit surfaces missing annotator/label metadata, non-specific family labels, exact duplicate time ranges, and overlapping different-family labels that merit listening review. Overlap may be valid polyphony and is never auto-rejected. Existing annotations and feature payloads are preserved; the new review table is created idempotently. See `docs/DATASET_GOVERNANCE_V0_7_1.md`.

## V0.8.0 — AI Model Validation & Research Engine
- Adds repeated recording-group holdout evaluation for the nearest-centroid instrument baseline.
- Only human-accepted annotations are included in this new evaluation endpoint; pending and rejected annotations are reported as excluded.
- Reports mean and standard deviation across repeats, per-class metric summaries, repeat-level results, and explicit recording-hash leakage checks.
- This is repeated grouped holdout, not k-fold cross-validation. It is a validation aid, not a production instrument recognizer or evidence of external generalization.
- Endpoint: `POST /api/dataset/instrument-repeated-evaluation?repeats=10` (3–30 repeats).
- No database schema migration; previous routes and features remain available.

## V0.8.1 — Exploratory Instrument Model Benchmark
- Adds side-by-side comparison of standardized Nearest Centroid, inverse-distance k-NN (k=3), and Gaussian Naive Bayes.
- All three classifiers are evaluated on identical repeated recording-group holdout splits, with scaling fitted on training data only.
- Reports Accuracy and Macro-F1 mean ± population standard deviation, repeat-level metrics, confusion matrices, and source-hash leakage checks.
- Only human-accepted annotations are included; pending and rejected counts are disclosed.
- Endpoint: `POST /api/dataset/instrument-model-comparison?repeats=10` (3–30 repeats).
- The Macro-F1 ordering is exploratory only. This is not nested validation, final model selection, or evidence of external generalization. See `docs/MODEL_COMPARISON_V0_8_1.md`.


## V0.8.2 — Permutation Feature Importance & Model Interpretability
- Extends the V0.8.1 model comparison with held-out permutation feature importance for Nearest Centroid, k-NN (k=3), and Gaussian Naive Bayes.
- Reuses identical recording-group splits. The scaler and classifier are fitted on training data only; test columns are shuffled only for evaluation.
- Runs five deterministic permutations per feature per split and reports mean/std Macro-F1 drop, sorted by mean drop. Negative values are retained rather than clipped.
- The interface displays the top eight features for each model in Arabic, French and English.
- Interpretation is exploratory: correlated descriptors can share/mask importance and small held-out groups make estimates unstable. Values are not causal effects or universal acoustic importance.
- No database schema migration; accepted-label policy and previous analysis modules remain unchanged. See `docs/FEATURE_IMPORTANCE_V0_8_2.md`.


## V0.9.0 — External Dataset Validation
1. Build the training dataset in the existing Timbre Dataset Lab and have expert reviewers accept the annotations.
2. Use the separate **Independent external test collection** panel for genuinely independent recordings. Do not reuse recordings, excerpts or alternate encodings of the same performance from training.
3. Review and accept the external labels separately. Pending and rejected external annotations are excluded.
4. Check external-test readiness. The external collection must cover all training classes; at least one distinct external recording per class is required to run, while three or more per class are recommended.
5. Run the fixed external evaluation. The app fits each baseline on accepted training annotations only and evaluates accepted external annotations once. Keep this collection frozen; do not use its results for model selection or tuning.

The source-hash guard detects exact file reuse, not alternate encodings or excerpts from the same performance. Human reviewers must independently ensure source provenance. This release evaluates the three existing baseline classifiers; it does not add a production-ready automatic instrument recognizer.

- `GET /api/dataset/external-test-readiness`, `POST /api/dataset/external-test-evaluation`, `GET /api/dataset/external-test-runs`



## V0.9.2 — Inter-Annotator Reliability

- Pairwise agreement (Cohen’s kappa) for instrument-family or specific instrument labels on exactly matched source/time segments.
- Training and external-test partitions are evaluated separately.
- Conflicting same-annotator votes are excluded transparently; small samples and undefined kappa are flagged.
- This statistic measures annotation consistency, not label truth or classifier accuracy. See `docs/ANNOTATOR_AGREEMENT_PROTOCOL_V0_9_2.md`.

## V0.9.1 — Tunisian & Global Music Dataset
- Adds a starter controlled vocabulary for Tunisian, Maghrebi, Arabic, African and global musical traditions and genres.
- Captures recording-level country, region, tradition, genre, artist, year, source and rights metadata independently of instrument annotations.
- Keeps training and external-test metadata partitions separate and keyed by source SHA-256.
- Adds a provenance catalog and CSV export.
- The vocabulary is extensible and not an exhaustive or definitive ethnomusicological taxonomy. No audio samples or labels are fabricated. See `docs/GLOBAL_DATASET_PROTOCOL_V0_9_1.md`.

## V0.9.3 — Multi-label instrument presence

A polyphonic segment may contain several audible instruments. In the Timbre Dataset Lab, first review and accept the parent segment annotation, then use **Multi-label Instrument Presence** to add each audible instrument as a separate label. Each label has its own confidence value, annotator, evidence note and review decision. The multi-label baseline uses only accepted parent segments and accepted instrument-presence labels.

The new exploratory one-vs-rest nearest-centroid baseline reports per-label precision/recall/F1, macro/micro F1, Hamming loss and subset accuracy. It splits by complete source-recording SHA-256 groups and fits standardization on training segments only. Readiness requires at least two eligible labels with three independent recordings each; underrepresented labels are reported as warnings and excluded from this baseline. The split retains at least two training recordings per eligible label.

**Important:** exhaustive multi-label annotation is required. Any audible instrument omitted from a segment's labels is treated as absent and can count as a false negative. This is an interpretable research baseline, not a production instrument recognizer or source-separation model. The exact source hash does not detect alternate encodings or excerpts from the same performance; review provenance independently. See `docs/MULTI_LABEL_INSTRUMENT_PROTOCOL_V0_9_3.md`.

- `POST /api/dataset/multi-instrument-labels`, `GET /api/dataset/multi-instrument-labels`, `PATCH /api/dataset/multi-instrument-labels/{label_id}/review`
- `GET /api/dataset/multi-instrument-readiness`, `POST /api/dataset/multi-instrument-baseline-evaluation`


## V0.9.4 — Optional audio source separation
TNMAA can optionally call a locally installed Demucs package to estimate vocals, drums, bass, and other stems (and guitar/piano with compatible models). This is an optional feature; Demucs is not installed automatically. See `docs/SOURCE_SEPARATION_PROTOCOL_V0_9_4.md` and `backend/requirements-separation.txt`. Generated stems are estimates, not ground truth, and require human review.


## V0.9.5 — Stem-aware analysis
After an optional source-separation job completes, use the **Analyze separated stems** action to measure every available stem independently. General measurements include loudness, peak/RMS, crest factor, frequency-band energy and spectral descriptors. Vocal stems receive optional pYIN pitch/melody analysis; drum stems receive exploratory onset-grid analysis; bass/other/guitar/piano stems receive timbre descriptors. Results are stored with the stem SHA-256 and separation-job provenance and can be exported as long-format CSV. See `docs/STEM_AWARE_ANALYSIS_PROTOCOL_V0_9_5.md`.

## V0.9.6 — Comparative stem analysis
The Comparative Stem Dashboard compares two previously analyzed separation jobs for the same stem category. It reports side-by-side saved metrics and B − A differences, retains source/stem hashes and model provenance, and exports a comparison CSV. Missing values remain blank; this is a descriptive comparison, not a quality score. See `docs/COMPARATIVE_STEM_ANALYSIS_PROTOCOL_V0_9_6.md`.

## V0.9.7 — Reference Benchmark Dashboard
The 2020–2025 benchmark manager can now generate a descriptive report from linked audio analyses and export a long-format CSV. Reference statistics use only linked tracks marked `reference`; experimental deviations are shown only when measurements and a valid reference spread exist. Unlinked tracks remain missing, and no values are imputed. See `docs/REFERENCE_BENCHMARK_PROTOCOL_V0_9_7.md`.


## Research Readiness & Data Audit (V1.0.0)

V1.0.0 adds a transparent completeness audit for benchmark corpora. It reports linked reference and experimental analyses, core measurement availability, the minimum distinct-year coverage for descriptive trends, and separate counts for recording metadata and rights documentation. JSON is available at `/api/benchmarks/{set_id}/readiness` and CSV at `/api/benchmarks/{set_id}/readiness.csv`. The audit is not a scientific-validity certificate, does not infer metadata-to-track links, and does not make legal determinations about rights. See `docs/RESEARCH_READINESS_AUDIT_V1_0_0.md`.

## Musical Evolution & Trend Analysis (V0.9.9 — retained in V1.0.0)

The benchmark workspace can calculate year-indexed measurement series for linked reference tracks. It estimates a descriptive OLS slope per year and Pearson r only when at least three distinct reference years have actual values. Experimental tracks such as Barrani are displayed separately and excluded from the reference trend fit. The long-format CSV preserves each observed track-year-metric value. No interpolation, imputation, p-values or causal claims are generated. Use comparable analyzer versions and settings, particularly for frequency-band energy. See `docs/MUSICAL_EVOLUTION_TREND_PROTOCOL_V0_9_9.md`.

## YouTube Analytics & Music Performance (V1.1.0)

TNMAA can import researcher-exported YouTube Studio CSV snapshots and link one video to each benchmark track. Supported fields include views, impressions, impressions CTR, watch time, average view duration, average percentage viewed, likes, comments, shares and subscribers gained. The latest dated snapshot per video is used in the report; snapshots are not summed. The report pairs available YouTube metrics with real linked audio measurements and reports exploratory Pearson associations only when at least three paired tracks are available. These associations are descriptive, not causal, and require careful harmonization of reporting windows and documentation of video age, promotion, audience, geography and traffic source. No YouTube account connection or automatic API retrieval is included. See `docs/YOUTUBE_ANALYTICS_PROTOCOL_V1_1_0.md`.

- `POST /api/youtube/import-csv`, `POST /api/youtube/snapshots`, `GET /api/youtube/videos`
- `GET /api/youtube/benchmarks/{set_id}/report`, `GET /api/youtube/benchmarks/{set_id}/report.csv`


## YouTube Campaign & Advertising Research Lab (V1.2.0)

Paid-campaign daily exports are imported separately from YouTube Studio snapshots. The CSV template is `data/templates/youtube_ads_campaign_template.csv`; required columns are Campaign ID, Date (YYYY-MM-DD), Impressions and Clicks. Optional fields are Campaign, Video ID, Cost, Currency (ISO 4217), Video views and Conversions. Cost requires a currency code. The phase report sums daily counts and recomputes aggregate CTR, CPV and CPC; it never averages daily rates or converts currencies. Define inclusive, non-overlapping pre/during/post windows in the dashboard. Missing values are not treated as zero, and incomplete metric totals are suppressed. Results are descriptive only, not causal campaign-lift estimates. See `docs/YOUTUBE_CAMPAIGN_RESEARCH_PROTOCOL_V1_2_0.md`.


## Paid vs Organic Traffic Impact Analysis (V1.3.0)

Import a YouTube Studio traffic-source CSV (not only the aggregate video-level snapshot export) and a matching Google Ads campaign export. The module uses a conservative allowlist to classify recognized YouTube discovery/navigation sources as `organic_youtube`; explicitly paid labels are `paid_advertising`; other named sources remain `non_paid_other`; unknown labels remain `unknown`. The report requires the same video ID and overlapping date interval in both exports. Google Ads and Studio view counts are displayed separately because their definitions and attribution can differ. This is descriptive analysis, not a causal campaign-lift estimate. See `docs/YOUTUBE_PAID_VS_ORGANIC_IMPACT_PROTOCOL_V1_3_0.md`.


## V1.4.0 — YouTube Audience Retention Lab

The V1.4.0 module imports researcher-supplied audience-retention curve points, stores them separately from Studio snapshots and Ads campaign rows, and provides descriptive curve statistics, local drop/rise flags, optional music-section labels, and CSV exports. See `docs/YOUTUBE_AUDIENCE_RETENTION_PROTOCOL_V1_4_0.md` for the required schema and interpretation limits. Retention points must come from an authorized, documented source or researcher transcription; the application does not invent curve samples.


## V1.5.0 — Music Structure × Audience Retention

V1.5.0 adds researcher-labelled section-map import and temporal alignment with audience-retention curves. Optional section-level audio descriptors can be correlated descriptively with section retention. See `docs/MUSIC_STRUCTURE_RETENTION_PROTOCOL_V1_5_0.md` for input definitions and limitations.
