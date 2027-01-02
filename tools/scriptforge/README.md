# ScriptForge

Script-writing tool for viral 3D animated cartoon Shorts, built from live research
into million-view formats (see `RESEARCH.md`). No API key / internet needed.

## Use
```bash
cd ~/workspace/tools/script-forge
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
GitHub: ready to publish under MiloForge tools when approved (not pushed yet).

## v2 — Storyboard + style memory
```bash
python3 script_forge.py storyboard "child throws birthday cake on a biker because nobody came to his birthday" --out examples/birthday-storyboard.md
python3 script_forge.py memory
python3 script_forge.py learn --like "hook shot first biker friends surprise" --format hook-first --note "Storyboard pehle, dialogues ke saath"
python3 script_forge.py learn --dislike "simple summary greeting opener"
```
- Hook-first house style: Scene 1 = middle/damage shot, then rewind, reason, angry-to-kind payoff.
- Full storyboard: shot, camera, location, characters, action, every dialogue + emotion, caption, transition, generation prompt.
- Fixed main character: 8-9 year old boy (same every story), English audience.
- `style_profile.json` = seeded taste; `style_memory.json` = learned taste (created by `learn`, weights grow with feedback so style need not be re-explained).


## v3: variety engine (anti-repetitive)
```bash
python3 script_forge.py plan --count 50 --out examples/episodes-50.md  # 50 x 60s ideas
python3 script_forge.py variety          # archetype/hook mix + repetition risk
python3 script_forge.py generate x --episode 7 --seconds 60  # storyboard for ep 7
```
12 archetypes (kindness-chain, mystery, race, rescue, invention,
misunderstanding, lost-and-found, talent, animal, secret-help, science,
competition), 12 hook types, rotating locations/cast/emotions/payoffs.
Same main character every episode; structure itself changes so the channel
does not look templated (YouTube inauthentic-content policy, see RESEARCH.md).
