# CaptionPop — MiloForge
Animated word-by-word pop captions (ASS karaoke highlight + scale pop) with automatic silence cutting. Reuses faster-whisper word timings from caption-timing.

## Usage
`python3 captionpop.py input.mp4 [-o output.mp4] [--no-silence-cut] [--words-per-line 3] [--model small]`

## Test (2026-12-30) — PASS
Sample 30.0s vertical video with 2s pauses: `silences_cut=3 words=75 in=30.0s out=25.1s`, output 1080x1920 with audio. Runtime ~100s on this CPU (whisper small).

## Limits
- English default; other languages need --language and whisper accuracy varies.
- Silence cut uses a fixed dB threshold; quiet speech can be cut. Check output.
- One caption style only; no emoji/keyword colouring yet.
- Not sale-ready: needs clean packaging, installer, licence notices, faster model option.

## Licence notes
faster-whisper MIT; Whisper model MIT; ffmpeg LGPL/GPL depending build — verify bundled build before selling.
