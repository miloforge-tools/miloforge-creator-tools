# Third-party licence check

Checked 2026-12-30 from each tool's README/code. Verify exact bundled versions again before selling or bundling binaries/models.

| Tool | Component | Licence | Risk / action before live |
|---|---|---|---|
| CaptionPop | faster-whisper | MIT | OK, keep notice |
| CaptionPop | Whisper model | MIT | OK, keep notice |
| CaptionPop | ffmpeg | LGPL or GPL depending on build | Do not bundle ffmpeg binary until build licence verified; require user-installed ffmpeg |
| ShortsClipper | faster-whisper / Whisper model | MIT | OK, keep notice |
| ShortsClipper | ffmpeg | LGPL/GPL by build | Same as above |
| FacelessForge | Pillow (PIL) | HPND | OK, keep notice |
| FacelessForge | Kokoro voice via VoiceForge | Apache-2.0 | OK, keep notice |
| FacelessForge | Fonts (Noto/DejaVu) | Open font licences | Verify exact bundled font file before shipping; do not bundle unverified fonts |
| VoiceForge | Kokoro-82M weights | Apache-2.0, commercial use allowed | OK, keep notice; models not in repo |
| VoiceForge | kokoro-onnx | MIT | OK |
| VoiceForge | espeak-ng phonemizer | GPL-3.0 | Highest risk: check obligations before bundling/selling; safest is user-installed system dependency, not bundled |
| SubTranslate | Argos Translate | MIT | OK |
| SubTranslate | OPUS language models | Per-pair, varies | Check each language pair licence before offering it commercially |
| SubTranslate | CTranslate2 | MIT | OK |
| SubTranslate | SentencePiece | Apache-2.0 | OK |
| SubTranslate | Kokoro dub voice | Apache-2.0 | OK |

## Rules for the public package
- No model weights, no .venv packages, no test media with private content in the repo.
- Keep a NOTICE file with third-party copyright/licence texts when distributing.
- No stock, music, fonts or voice likeness without a verified licence/consent.
