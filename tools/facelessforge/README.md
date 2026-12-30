# FacelessForge — MiloForge
Script -> faceless vertical Short: Kokoro voiceover, locally generated gradient title cards (or user-supplied images), burned captions timed to voice duration. No stock scraping.

## Usage
`python3 facelessforge.py --script script.txt --title "HOOK" -o short.mp4 [--images a.jpg b.jpg]`

## Test (2026-12-30) — PASS
3-sentence script: output 9.0s, 1080x1920, 3 scenes, 26 words, voice+video+audio present. Runtime ~50s.

## Limits
- Visuals are simple cards unless user supplies images/clips; no AI video, no stock library.
- Caption timing is even word-rate, not word-level forced alignment.
- Not sale-ready: needs licensed visual library or user-media workflow, music, packaging.

## Licence notes
Kokoro model Apache-2.0; PIL HPND; fonts Noto/DejaVu open licences — verify exact bundled font.
