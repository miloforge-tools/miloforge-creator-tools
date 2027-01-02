#!/usr/bin/env python3
"""ScriptForge — viral 3D cartoon Shorts script writer/analyzer.

Rule-based intelligence built from researched viral patterns (see RESEARCH.md):
odd-act hook in second 1, stakes, mockery, first-test failure, escalation,
late reveal, doubters' faces, loop ending, micro-loops, one simple object.
No API key, no internet needed. Generates production-ready scripts:
hook, timed scenes, dialogues (voice INSIDE clip), MotionVeo-style visual
prompts, captions, title, pin comment, and a viral-pattern score.
"""
import argparse, json, re, sys
from dataclasses import dataclass, field, asdict

FORMATS = {
 "odd-act": "Mocked hero does something odd; reason revealed late; doubters proved wrong.",
 "moral-twist": "Wish -> mistake -> worse -> kind turn -> one-line moral.",
 "underdog": "Laughed at -> first attempt fails -> wins in front of the same crowd.",
 "karma": "Selfish trick works daily -> returns on its maker -> he changes.",
 "explainer": "Everyday detail -> one simple object -> three beats -> loop ending.",
}
HOOK_TEMPLATES = [
 "{hero} {odd_act} — and everyone watching thought he had lost his mind.",
 "Nobody understood why {hero} {odd_act}. Not until the last ten seconds.",
 "{hero} {odd_act} in front of the whole crowd. The owner just smiled.",
 "They laughed when {hero} {odd_act}. They stopped laughing at the end.",
 "One {object}. That is all {hero} needed to silence everyone.",
]
BANNED_OPENERS = ["did you know", "hello", "welcome", "in this video", "today we"]

@dataclass
class Scene:
    n:int; time:str; beat:str; visual:str; dialogue:str; caption:str; prompt:str

@dataclass
class Script:
    title:str; format:str; hook:str; character:str; scenes:list=field(default_factory=list)
    pin_comment:str=""; score:dict=field(default_factory=dict); words:int=0; seconds:int=0

def clean(s): return re.sub(r"\s+"," ",(s or "").strip().rstrip("."))

def score_script(text, hook=""):
    t=text.lower(); checks={}
    checks["hook_odd_act_first_line"]= bool(hook) and not any(b in hook.lower() for b in BANNED_OPENERS)
    checks["stakes_or_mockery"]= any(w in t for w in ["laugh","mock","crowd","rival","owner","teacher","shocked","lose","angry"])
    checks["first_test_fails"]= any(w in t for w in ["fail","worse","again","still","didn't work","not enough","laughed harder"])
    checks["late_reveal"]= any(w in t for w in ["because","the truth","nobody knew","that is why","turned out","in fact","doubled","silence everyone","just watch"])
    checks["micro_loop"]= t.count("but then")+t.count("nobody noticed")+t.count("wait")>=1
    checks["no_outro"]= "follow for more" not in t and "subscribe" not in t
    checks["comment_bait"]= "?" in text
    words=len(text.split()); checks["length_120_230_words"]=120<=words<=230
    return {"checks":checks,"score":round(100*sum(checks.values())/len(checks)),"words":words,
            "est_seconds":round(words/2.6)}  # ~156 wpm narration/dialogue pace

def generate(idea, fmt="underdog", hero="a 17-year-old boy with messy black hair, blue hoodie and red sneakers",
             name="Arham", seconds=48, style="3D Pixar-style cartoon, vertical 9:16, cinematic light"):
    idea_c=clean(idea) or "throws paint on an expensive car outside school and paints a lion on it"
    obj_match=re.search(r"\b(car|paint|nail|clay|apple|key|phone|ball|shoe|umbrella|coin|box|door|bike)\b",idea_c,re.I)
    obj=(obj_match.group(1).lower() if obj_match else "one small thing")
    hook=HOOK_TEMPLATES[2].format(hero=name,odd_act=idea_c,object=obj) if fmt=="underdog" else \
         HOOK_TEMPLATES[0].format(hero=name,odd_act=idea_c,object=obj)
    # Beat sheet: (beat, visual, dialogue, caption) — dialogue spoken INSIDE clip (lip-sync rule)
    beats={
     "underdog":[
      ("HOOK / ODD ACT","Crowd outside school. Hero acts; gasps, phones up.",f"Crowd kid: 'Oh no! What did he just do?!'","HE DID WHAT?!"),
      ("STAKES","Owner/rival steps forward; crowd expects anger.",f"Owner, calm, sipping coffee: 'Wait. Let him finish.'","WHY IS HE SMILING?"),
      ("MOCKERY","Rivals laugh, point, shake heads.",f"Rival: 'He ruined it. Completely ruined it.'","EVERYONE LAUGHED"),
      ("FIRST TEST FAILS","First attempt looks messy/wrong; laughter gets louder.",f"{name}, quiet: 'Just watch.'","IT LOOKS WORSE..."),
      ("MICRO-LOOP","Close-up: one detail nobody noticed changes meaning.","Narrator/crowd whisper: 'Wait... look at that.'","WAIT. LOOK CLOSER"),
      ("ESCALATION","Time pressure: bell rings / crowd grows / rival taunts again.",f"Rival: 'Give up. You are embarrassing yourself.'","NO WAY BACK NOW"),
      ("DOUBTERS' FACES","Faces change first: laughter dies, jaws drop. No dialogue, music swell.","(silence, then one gasp)","..."),
      ("REVEAL / WIN","Finished result revealed in full glory; crowd cheers.",f"Owner: 'Incredible. You just doubled its value!'","HE DOUBLED THE VALUE"),
      ("LOOP END","Hero walks off; final frame mirrors frame 1 angle.",f"{name}: 'I never ruin things. I finish them.'","WOULD YOU HAVE WAITED?"),
     ],
     "odd-act":[
      ("HOOK / ODD ACT","Hero does the odd act mid-action, no intro.",f"Onlooker: 'Why is he doing that?!'","WHY?!"),
      ("STAKES","Show what he can lose if he is wrong.",f"Rival: 'One mistake and you are finished.'","EVERYTHING TO LOSE"),
      ("MOCKERY","Crowd laughs, one short mean line.",f"Crowd: 'He has lost his mind.'","THEY LAUGHED"),
      ("FIRST TEST FAILS","First test fails publicly.",f"{name}: 'Again.'","IT FAILED"),
      ("WORSE","Night/storm/deadline; pressure doubles.","Narrator: 'But then, it got worse.'","IT GOT WORSE"),
      ("BIG MOMENT","The moment arrives; doubters' faces first.","(gasp, silence)","NOW WATCH"),
      ("LATE REVEAL","One simple reason, tied to everyday life, one real detail.",f"{name}: 'That is exactly why I did it.'","THAT'S WHY"),
      ("LOOP END","Final picture echoes opening frame; no outro.","(music ends on reveal)","NOW IT MAKES SENSE"),
     ],
     "moral-twist":[
      ("HOOK / WISH","Hero wants one thing, already in scene.",f"{name}: 'I just need one chance.'","ONE WISH"),
      ("WORLD + FRIEND","Same small cast introduced.",f"Friend: 'Be careful what you wish for.'",""),
      ("MISTAKE","Greed/pride/laziness/fear drives wrong choice.",f"{name}: 'Nobody will ever know.'","THE MISTAKE"),
      ("WORSE","It gets worse once; someone kind is hurt.","(quiet, sad music)","IT GOT WORSE"),
      ("KIND TURN","Hero chooses better / someone helps.",f"{name}: 'I am sorry. Let me fix it.'","THE TURN"),
      ("HAPPY END + MORAL","Warm ending, moral in ONE short line, nothing after.","On-screen: 'Kindness always comes back.'","KINDNESS COMES BACK"),
     ],
     "karma":[
      ("HOOK / TRICK","Hero's selfish trick shown working, daily.",f"{name}: 'Easy money. Every single day.'","EASY MONEY?"),
      ("IT WORKS","Money/success piles up; he smiles.",f"Customer: 'Again? Fine, just fix it.'","IT ALWAYS WORKED"),
      ("MICRO-LOOP","One detail he never counted comes back.","Narrator: 'But then, one day...'","BUT THEN..."),
      ("RETURNS ON HIM","His own trick hits someone he loves / himself.",f"{name}: 'No... this one is mine.'","HIS OWN TRICK"),
      ("REALIZATION","Hospital/quiet scene; remorse.",f"Doctor/Friend: 'Two more minutes would have been too late.'","TOO LATE?"),
      ("CHANGE","He undoes the trick nightly, free help sign.",f"{name}: 'Never again. Not for anyone.'","HE CHANGED"),
      ("MORAL END","Hand-in-hand warm final frame.","On-screen: 'What you do to others comes back to you.'","IT COMES BACK"),
     ],
     "explainer":[
      ("HOOK","Everyday detail nobody notices, shown close.","Narrator: 'You walk past this every day.'","YOU NEVER NOTICED"),
      ("ONE OBJECT","One simple object explains everything.","Narrator: f'It starts with one {obj}.'","ONE THING"),
      ("BEAT 1","First person/choice, visual gag on the word.","Narrator: 'The first one...'","ONE"),
      ("BEAT 2","Second choice, stakes rise.","Narrator: 'The second one...'","TWO"),
      ("BEAT 3","Third choice breaks pattern.","Narrator: 'But the third one...'","BUT THE THIRD..."),
      ("TWIST + LOOP","Payoff echoes opening line/frame.","Narrator: 'And that is why you walk past it.'","NOW YOU SEE IT"),
     ],
    }
    rows=beats.get(fmt,beats["underdog"])
    per=max(4,round(seconds/len(rows)))
    scenes=[]
    for i,(beat,visual,dialogue,caption) in enumerate(rows,1):
        prompt=(f"{style}. Same character every scene: {hero}. Scene: {visual} "
                f"Story idea: {idea_c}. Character speaks this exact English dialogue inside the clip "
                f"with natural lip-sync, voice generated in-clip, no separate voiceover: {dialogue} "
                f"No subtitles, no text, no watermark, moving camera, expressive faces.")
        scenes.append(Scene(i,f"{(i-1)*per:02d}-{(i)*per:02d}s",beat,visual,dialogue,caption,prompt))
    title_options=[f"He Did It in Front of Everyone... Then THIS Happened",
                   f"They Laughed at {name}. Big Mistake.",
                   f"The {obj.title()} That Silenced Everyone"]
    full=" ".join(s.dialogue+" "+s.visual for s in scenes)
    sc=score_script(full,hook)
    return Script(title_options[1],fmt,hook,f"{name}: {hero}",scenes,
                  "Would you have waited, or stopped him? Tell me honestly 👇",sc,sc["words"],seconds),title_options

def render(script,titles):
    L=[f"# {script.title}","",f"**Format:** {script.format} — {FORMATS[script.format]}",
       f"**Character (fixed, every video):** {script.character}",
       f"**Target:** {script.seconds}s vertical 9:16 | **Viral-pattern score:** {script.score['score']}/100",
       "","## Title options"]+[f"{i}. {t}" for i,t in enumerate(titles,1)]+[
       "","## Hook (second 1, odd act — no greeting)",script.hook,"","## Scenes"]
    for s in script.scenes:
        L+=[f"### Scene {s.n} [{s.time}] {s.beat}",f"- Visual: {s.visual}",
            f"- Dialogue (in-clip voice, lip-sync): {s.dialogue}",
            f"- Caption (≤7 words): {s.caption}",f"- Generation prompt: {s.prompt}",""]
    L+=["## Pin comment",script.pin_comment,"","## Score checks",
        json.dumps(script.score,indent=2),"",
        "Rules: voice inside clip only; same character sheet every scene; first cut by 2s; "
        "visual change every 4-6s; no outro; end frame loops to frame 1."]
    return "\n".join(L)

def main():
    p=argparse.ArgumentParser(prog="script-forge",description="Viral 3D cartoon Shorts script writer/analyzer")
    sub=p.add_subparsers(dest="cmd",required=True)
    g=sub.add_parser("generate"); g.add_argument("idea"); g.add_argument("--format",choices=FORMATS,default="underdog")
    g.add_argument("--name",default="Arham"); g.add_argument("--seconds",type=int,default=48)
    g.add_argument("--hero",default="a 17-year-old boy with messy black hair, blue hoodie and red sneakers")
    g.add_argument("--out"); g.add_argument("--json",action="store_true")
    a=sub.add_parser("analyze"); a.add_argument("file")
    sub.add_parser("formats"); sub.add_parser("hooks")
    args=p.parse_args()
    if args.cmd=="formats":
        for k,v in FORMATS.items(): print(f"{k}: {v}")
    elif args.cmd=="hooks":
        for h in HOOK_TEMPLATES: print("-",h)
    elif args.cmd=="analyze":
        text=open(args.file,encoding="utf-8").read()
        print(json.dumps(score_script(text,text.splitlines()[0] if text else ""),indent=2))
    else:
        script,titles=generate(args.idea,args.format,args.hero,args.name,args.seconds)
        out=json.dumps(asdict(script),indent=2) if args.json else render(script,titles)
        if args.out:
            open(args.out,"w",encoding="utf-8").write(out); print(f"Wrote {args.out} (score {script.score['score']}/100)")
        else: print(out)
if __name__=="__main__": main()
