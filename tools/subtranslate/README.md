# SubTranslate — MiloForge
Offline subtitle translation (Argos packages via CTranslate2+SentencePiece) + light dubbing with Kokoro preset voice fitted per cue.

## Usage
`python3 subtranslate.py --install en es` (one-time package download)
`python3 subtranslate.py subs.srt --from en --to es -o subs.es.srt [--dub dub.wav]`

## Test (2026-12-30) — PASS
en->es 2 cues: "This town is on fire..." -> "Esta ciudad está ardiendo, pero no puedes ver las llamas." Dub WAV 9.0s, voice ef_dora. Runtime ~42s.

## Limits
- Only en->es package installed/tested; each pair needs its own download. Urdu pair availability/quality untested.
- Translation quality below DeepL/Google; dub one synthetic voice, no lip-sync, speed-fitted timing can sound rushed.
- Not sale-ready: needs language pack manager, quality checks, packaging, licence notices.

## Licence notes
Argos Translate MIT; language models from OPUS (check per-pair licence); CTranslate2 MIT; SentencePiece Apache-2.0; Kokoro Apache-2.0.
