# VoiceForge — MiloForge
Commercial voiceover with Kokoro-82M preset synthetic voices. No voice cloning, nobody's real voice copied. Test below is our own internal use.

## Usage
`python3 voiceforge.py "Your script" -o out.wav [--voice af_heart] [--speed 1.0] [--lang en-us]`
`python3 voiceforge.py --list-voices` (54 voices: en/es/fr/hi/it/ja/pt/zh)

## Test (2026-12-30) — PASS
"This town is on fire, but you cannot see the flames. Welcome to Voice Forge, our own voiceover tool."
-> 6.10s WAV 24kHz, mean -22.2dB max -3.5dB. Transcribed back with faster-whisper small: exact text recovered. Runtime ~27s incl. model load on this CPU.

## Limits
- Preset voices only; quality below ElevenLabs; Urdu voice not available in Kokoro v1.0.
- Long scripts: chunking not yet added; test was 100 chars.
- Model files 338MB in models/; deps 183MB in .venv-pkgs/.
- Not sale-ready: needs installer, chunking, loudness normalisation, licence notice bundle.

## Licence notes
Kokoro-82M weights Apache-2.0 (commercial use allowed); kokoro-onnx MIT; espeak-ng GPL-3.0 (phonemizer dependency — check obligations before bundling/selling).
