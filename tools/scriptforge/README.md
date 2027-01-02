# ScriptForge

Script-writing tool for viral 3D animated cartoon Shorts, built from live research
into million-view formats (see `RESEARCH.md`). No API key / internet needed.

## Use
```bash
cd tools/scriptforge
python3 script_forge.py formats
python3 script_forge.py generate "throws paint on an expensive car outside school and paints a lion on it" --format underdog --seconds 48 --out examples/car-story.md
python3 script_forge.py generate "a mechanic drops nails every night to earn money" --format karma
python3 script_forge.py analyze examples/car-story.md
python3 script_forge.py hooks
```

Output: title options, second-1 odd-act hook, timed scenes, in-clip dialogues
(lip-sync rule: voice generated inside the clip, never added separately),
generation prompts with fixed character, ≤7-word captions, pin comment,
viral-pattern score with checks.

Formats: `odd-act`, `moral-twist`, `underdog`, `karma`, `explainer`.
Default hero: fixed 17-year-old boy, messy black hair, blue hoodie, red sneakers
(same character every video; only story changes). Override with `--hero/--name`.

## Honest limits
Rule-based pattern engine, not an LLM: it structures and scores scripts using
researched viral beats; final creative polish/dialogue approval stays with the
creator. It does not copy any channel's scripts/characters — formats only.
Part of MiloForge Creator Tools.
