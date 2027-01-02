# MiloForge Creator Tools

**Make Shorts cleaner, faster, and ready to post.**

MiloForge is a toolkit for short-form video creators. It runs locally on your own computer — your videos are not uploaded to a MiloForge server.

> Free: 3 runs/day. Pro: $9/month or $79/year — https://polar.sh/miloforge

## Flagship tools

| Tool | What it does |
|---|---|
| CaptionPop | Animated word-by-word pop captions with automatic silence cutting |
| ShortsClipper | Long video to vertical 1080x1920 Shorts with hook scoring and burned captions |
| FacelessForge | Script to faceless vertical Short: synthetic voiceover, title cards or your images, captions |
| VoiceForge | Commercial voiceover with preset synthetic voices. No voice cloning |
| SubTranslate | Offline subtitle translation plus light synthetic-voice dubbing |
| ScriptForge | Viral-pattern script writer for 3D animated cartoon Shorts: hook, timed scenes, dialogues, captions, score |

## Free and Pro

- **Free:** 3 tool runs per day, so you can test on real videos.
- **Pro:** USD 9/month — unlimited local runs of the included tools, updates while subscribed, priority bug-fix support.
- **Pro Yearly:** USD 79/year — same as Pro at a lower yearly price.

Subscribe: https://polar.sh/miloforge

Note: a public source repository alone cannot enforce a daily limit. The free/Pro limit is enforced by the Pro licence/hosted check, not by this code copy. Do not expect limits to hold if full paid code is published publicly — see LICENSE-NOTE.md.

## Install

Requirements: Python 3.10+, ffmpeg and ffprobe on PATH.

```bash
git clone <repo-url>
cd miloforge-repo/tools/captionpop
pip install -r requirements.txt
python3 captionpop.py --help
```

Each tool folder has its own README with usage, limits and licence notes, and its own requirements.txt. VoiceForge and SubTranslate also need model files downloaded separately (see their READMEs); models are not stored in this repository.

## Usage examples

```bash
python3 tools/captionpop/captionpop.py input.mp4 -o output.mp4
python3 tools/shortsclipper/shortsclipper.py long.mp4 --out-dir clips/ --clips 3
python3 tools/facelessforge/facelessforge.py --script script.txt --title "HOOK" -o short.mp4
python3 tools/voiceforge/voiceforge.py "Your script" -o out.wav
python3 tools/subtranslate/subtranslate.py subs.srt --from en --to es -o subs.es.srt
python3 tools/scriptforge/script_forge.py generate "throws paint on an expensive car" --format underdog
```

## Honest limits

- MiloForge does not generate original AI video clips.
- Checks and scores are screening aids, not perfect judgement. Always watch the final video before posting.
- Transcription/translation quality varies by language and audio quality.
- VoiceForge uses preset synthetic voices only; it does not clone any real person's voice.

## Support

Support email: g9rebelboy@gmail.com
Product page: https://polar.sh/miloforge
