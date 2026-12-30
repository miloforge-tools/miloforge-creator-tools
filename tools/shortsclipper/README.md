# ShortsClipper — MiloForge
Long video -> vertical 1080x1920 Shorts. Windows scored by speech density + hook words in first 3s + audio energy; centre-crop or blurred-bg reframe; captions burned; report.json with hook text.

## Usage
`python3 shortsclipper.py long.mp4 --out-dir clips/ [--clips 3] [--length 35] [--fit crop|blur]`

## Test (2026-12-30) — PASS
30s sample, 2 clips x 12s: clip1 start 0s/30 words hook "This town is on fire..."; clip2 start 15s/31 words. Output 1080x1920. Runtime ~66s.

## Limits
- Scoring is heuristic (speech/energy), not true virality prediction; no face tracking, centre crop can cut speakers at edges.
- English transcription default. No B-roll, zooms, or speaker diarisation.
- Not sale-ready: needs face-aware reframe, UI, packaging, licence notices.

## Licence notes
faster-whisper/Whisper MIT; ffmpeg verify build licence before selling.
