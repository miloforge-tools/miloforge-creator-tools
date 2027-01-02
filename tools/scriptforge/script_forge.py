#!/usr/bin/env python3
"""ScriptForge v3 — viral 3D cartoon Shorts storyboard writer with style memory.

Built from researched viral patterns (RESEARCH.md) + the creator's own taste,
saved in style_profile.json (seed) and style_memory.json (learned, runtime):

* HOOK-FIRST: Scene 1 is the middle/damage shot lifted to the front
  (cake hits a face, suit gets cut, paint hits the car). Audience stops and
  asks WHY. Then the story rewinds, shows how it reached that shot, repeats
  it in context, and continues to a warm payoff.
* Fixed main character: an 8-9 year old boy, same in every story.
* English audience, English dialogues, voice INSIDE the clip (lip-sync).
* Full storyboard scene by scene: shot, camera, location, characters,
  action, every speaker's dialogue + emotion, caption, transition, prompt.
* Taste learning: `learn --like/--dislike` updates keyword/format weights in
  style_memory.json, so the next storyboard already knows the creator's style
  without being told again.

No API key, no internet needed. Rule-based pattern engine, not an LLM.
"""
import argparse, json, os, re, sys
from collections import Counter
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = HERE / "style_profile.json"
MEMORY = Path(os.environ.get("SCRIPTFORGE_MEMORY", HERE / "style_memory.json"))

FORMATS = {
 "hook-first": "Middle shot first -> rewind -> reason -> payoff. Hook TYPE rotates (shock/mystery/race/secret/countdown) so episodes never repeat.",
 "variety": "Auto-pick least-used archetype/location/payoff from history; repetition-risk checked.",
 "odd-act": "Mocked hero does something odd; reason revealed late; doubters proved wrong.",
 "moral-twist": "Wish -> mistake -> worse -> kind turn -> one-line moral.",
 "underdog": "Laughed at -> first attempt fails -> wins in front of the same crowd.",
 "karma": "Selfish trick works daily -> returns on its maker -> he changes.",
 "explainer": "Everyday detail -> one simple object -> three beats -> loop ending.",
}
BANNED_OPENERS = ["did you know", "hello", "welcome", "in this video", "today we"]
STOP = set("the a an and or to of in on at is it he she they his her with for from that this".split())

# ---------------------------------------------------------------- memory
def load_memory():
    mem = {}
    if SEED.exists():
        mem = json.loads(SEED.read_text(encoding="utf-8"))
    if MEMORY.exists() and MEMORY != SEED:
        learned = json.loads(MEMORY.read_text(encoding="utf-8"))
        # learned taste/history override/extend the seed
        taste = mem.setdefault("taste", {})
        lt = learned.get("taste", {})
        for key in ("format_weights", "liked_keywords", "disliked_keywords"):
            merged = dict(taste.get(key, {}))
            for k, v in lt.get(key, {}).items():
                merged[k] = merged.get(k, 0) + v
            taste[key] = merged
        taste["notes"] = list(dict.fromkeys(taste.get("notes", []) + lt.get("notes", [])))
        mem["history"] = mem.get("history", []) + learned.get("history", [])
        for k in ("audience", "language", "main_character", "hook_rule", "story_rules"):
            if k in learned:
                mem[k] = learned[k]
    return mem

def save_learned(learned):
    MEMORY.write_text(json.dumps(learned, indent=2, ensure_ascii=False), encoding="utf-8")

def keywords(text):
    return [w for w in re.findall(r"[a-z][a-z\-]{2,}", text.lower()) if w not in STOP]

def learn(like="", dislike="", fmt="", note=""):
    learned = {"taste": {"format_weights": {}, "liked_keywords": {},
                         "disliked_keywords": {}, "notes": []}, "history": []}
    if MEMORY.exists():
        learned = json.loads(MEMORY.read_text(encoding="utf-8"))
        learned.setdefault("taste", {}).setdefault("format_weights", {})
        for k in ("liked_keywords", "disliked_keywords", "notes"):
            learned["taste"].setdefault(k, {} if k != "notes" else [])
        learned.setdefault("history", [])
    t = learned["taste"]
    entry = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    if like:
        for w in keywords(like):
            t["liked_keywords"][w] = t["liked_keywords"].get(w, 0) + 1
        entry["like"] = like
    if dislike:
        for w in keywords(dislike):
            t["disliked_keywords"][w] = t["disliked_keywords"].get(w, 0) + 1
        entry["dislike"] = dislike
    if fmt:
        t["format_weights"][fmt] = t["format_weights"].get(fmt, 0) + 1
        entry["format"] = fmt
    if note:
        t["notes"].append(note); entry["note"] = note
    learned["history"].append(entry)
    save_learned(learned)
    return entry

def taste_summary(mem):
    t = mem.get("taste", {})
    top = lambda d, n=8: sorted(d.items(), key=lambda kv: -kv[1])[:n]
    return {"audience": mem.get("audience"), "main_character": mem.get("main_character"),
            "hook_rule": mem.get("hook_rule", {}).get("description"),
            "format_weights": top(t.get("format_weights", {})),
            "liked": top(t.get("liked_keywords", {})),
            "disliked": top(t.get("disliked_keywords", {})),
            "notes": t.get("notes", []), "learned_entries": len(mem.get("history", []))}

# ---------------------------------------------------------------- storyboard
@dataclass
class Dialogue:
    speaker: str; line: str; emotion: str = ""

@dataclass
class Scene:
    n: int; time: str; beat: str; shot: str; camera: str; location: str
    characters: list; action: str; dialogues: list; caption: str
    transition: str; prompt: str

@dataclass
class Script:
    title: str; format: str; hook: dict; character: str; audience: str
    scenes: list = field(default_factory=list); pin_comment: str = ""
    score: dict = field(default_factory=dict); seconds: int = 0
    taste_applied: dict = field(default_factory=dict)

def clean(s): return re.sub(r"\s+", " ", (s or "").strip().rstrip("."))

def score_script(text, hook=""):
    t = text.lower(); checks = {}
    checks["hook_first_middle_shot"] = any(w in t for w in ["hook", "why did", "who threw", "what did he"])
    checks["hook_no_greeting"] = bool(hook) and not any(b in hook.lower() for b in BANNED_OPENERS)
    checks["rewind_story_start"] = any(w in t for w in ["rewind", "earlier", "that morning", "before that"])
    checks["emotional_reason"] = any(w in t for w in ["because", "nobody", "alone", "no one", "no friends"])
    checks["angry_to_kind"] = any(w in t for w in ["angry", "sorry", "friends", "celebrate", "help"])
    checks["dialogue_every_scene"] = t.count("dialogue") >= 3 or text.count(": '") >= 4
    checks["micro_loop"] = any(w in t for w in ["wait", "but then", "look at that"])
    checks["no_outro"] = "follow for more" not in t and "subscribe" not in t
    checks["comment_bait"] = "?" in text
    words = len(text.split()); checks["length_120_320_words"] = 120 <= words <= 420
    return {"checks": checks, "score": round(100 * sum(checks.values()) / len(checks)),
            "words": words, "est_seconds": round(words / 2.6)}

def birthday_scenes(name, hero):
    """Creator's reference pattern, exactly as directed."""
    return [
     ("HOOK SHOT (middle shot first)", "Close-up, cake flying in slow motion",
      "Fast push-in, then freeze on the splat", "Street outside the house",
      ["Birthday kid", "Big-bearded biker on a sports bike"],
      "The kid throws the birthday cake out of the door. It lands straight on the biker's face as he rides past on his sports bike. Cream everywhere. He brakes hard.",
      [Dialogue("Biker", "Who threw cake on my face?!", "furious, wiping cream")],
      "WHO THREW THE CAKE?!", "Hard cut + rewind sound to earlier"),
     ("REWIND — STORY START", "Wide shot, quiet house", "Slow dolly in",
      "Home, dining table; mother in kitchen",
      ["Birthday kid", "Mother"],
      "Earlier that day. Mother is preparing the birthday in the kitchen. The kid sits alone at the table, cake in front of him, empty chairs all around. He keeps looking at the door. Nobody comes.",
      [Dialogue("Birthday kid", "No one came to my birthday...", "sad, small voice"),
       Dialogue("Mother (from kitchen)", "Just a minute, sweetie!", "busy, unaware")],
      "NOBODY CAME", "Cut to close-up of his face"),
     ("THE ANGER", "Close-up on kid, then cake lifted", "Handheld, shaky",
      "Dining room to front door", ["Birthday kid"],
      "His sadness turns to anger. He picks up the whole cake, marches to the door and throws it out with all his strength.",
      [Dialogue("Birthday kid", "I don't want this birthday!", "crying, angry")],
      "HE THREW IT OUT", "Match cut to Scene 1 angle"),
     ("HOOK SHOT IN CONTEXT + CONFRONTATION", "Same angle as Scene 1, now full speed",
      "Whip pan from biker to door", "Street, then inside the house",
      ["Biker", name + " (main character)", "Birthday kid"],
      "The cake hits the biker's face again — now we know why. He storms to the door in anger. " + name + ", the main character, is passing by and follows him inside. Both face the kid.",
      [Dialogue("Biker", "Who threw cake on my face?!", "angry, big beard, strong personality"),
       Dialogue("Birthday kid", "I threw it because nobody came to celebrate my birthday with me.", "tears, honest"),
       Dialogue(name, "Wait... let him finish.", "calm, kind")],
      "NOW WE KNOW WHY", "Biker's anger melts; phone out"),
     ("THE TURN — HELP ARRIVES", "Low angle, sports bikes arriving one by one",
      "Slow-motion hero shots, engines roaring", "Street outside the house",
      ["Biker", "His biker friends", name],
      "The biker calls his friends. One by one, big strong men with big beards arrive on sports bikes — same personality, older, powerful. " + name + " watches, smiling.",
      [Dialogue("Biker (on phone)", "Guys, come here. We have a birthday to celebrate!", "commanding, warm"),
       Dialogue("Biker friend", "We are here, little champ!", "cheerful")],
      "THE BIKERS CAME", "Cut inside, warm light"),
     ("PAYOFF — CELEBRATION", "Wide warm shot around the table", "Slow circle move",
      "Dining room, new cake on table",
      ["Birthday kid", "Mother", "Biker and friends", name],
      "Everyone sits around the cake together. Mother comes out of the kitchen and stops, stunned at the big bearded bikers around her son.",
      [Dialogue("Mother", "Are all these your friends?!", "shocked, happy"),
       Dialogue("Birthday kid", "Yes! They are my friends!", "proud, laughing"),
       Dialogue("Everyone", "Happy birthday!", "singing together")],
      "HE GOT HIS FRIENDS", "Final frame echoes Scene 1 door angle, now full of friends"),
    ]

def generic_scenes(idea, name, fmt):
    return [
     ("HOOK SHOT (middle shot first)", "Close-up on the damage moment", "Fast push-in, freeze",
      "Public place, crowd watching", [name + " (main character)", "Crowd", "Angry owner/rival"],
      f"Mid-action: {name} {idea}. Gasps. Phones up. Nobody understands why.",
      [Dialogue("Crowd kid", "Oh no! What did he just do?!", "shocked"),
       Dialogue("Owner/rival", "Hey! Why did you do that?!", "angry")],
      "WHY DID HE DO THAT?!", "Hard cut + rewind to earlier"),
     ("REWIND — STORY START", "Wide, quiet", "Slow dolly in", "Home/school, earlier that day",
      [name, "Family/friend"],
      "Earlier. We see the real problem: he is alone with it, nobody helping, time running out.",
      [Dialogue(name, "Nobody is going to help me...", "sad, determined")],
      "NOBODY HELPED HIM", "Cut to his decision"),
     ("THE DECISION", "Close-up, hands working", "Handheld", "Same place",
      [name], "He makes the strange choice that leads to the hook shot. First attempt looks wrong; laughter gets louder.",
      [Dialogue(name, "Just watch. Please.", "quiet, brave"),
       Dialogue("Rival", "He ruined it. Completely ruined it.", "mocking")],
      "IT LOOKS WORSE...", "Match cut to Scene 1"),
     ("HOOK SHOT IN CONTEXT", "Same angle as Scene 1, full speed", "Whip pan",
      "Public place", [name, "Crowd", "Owner/rival"],
      "The damage shot repeats — now the audience knows the emotional reason behind it.",
      [Dialogue(name, "I did it because I had no other way.", "honest, tears"),
       Dialogue("Owner/rival", "Wait... let him finish.", "anger melting")],
      "NOW WE KNOW WHY", "Faces change first"),
     ("THE TURN", "Doubters' faces, then reveal", "Slow zoom out", "Public place",
      [name, "Crowd", "Owner/rival"],
      "Wait — look at that. The result is revealed in full. Laughter dies, jaws drop, then cheers.",
      [Dialogue("Crowd", "Wait... look at that!", "amazed"),
       Dialogue("Owner/rival", "Incredible. You actually did it!", "proud")],
      "HE DID IT", "Warm music swell"),
     ("PAYOFF / LOOP END", "Wide warm final frame echoing Scene 1 angle", "Slow circle",
      "Same place, golden light", [name, "Everyone"],
      "Everyone together now. Final frame mirrors the hook frame — but full of friends instead of shock.",
      [Dialogue(name, "I never ruin things. I finish them.", "smiling")],
      "WOULD YOU HAVE WAITED?", "End on reveal, no outro"),
    ]

# ---------------------------------------------------------------- v3 variety engine
# Research basis (RESEARCH.md): YouTube inauthentic-content policy flags
# "templated storylines" and characters in "the same situation over and over
# again with the same outcome". Varying only the topic is NOT enough; vary
# structure, hook type, location, cast, emotion and payoff. This engine
# rotates 12 archetypes and scores repetition risk against history.
ARCHETYPES = {
 "kindness-chain": ("secret-act", "warmth", "chain-reaction"),
 "mystery-object": ("mystery", "curiosity", "reveal"),
 "challenge-race": ("race-start", "excitement", "photo-finish"),
 "rescue": ("danger", "fear-to-relief", "saved"),
 "invention": ("odd-act", "doubt-to-wonder", "it-works"),
 "misunderstanding": ("shock", "confusion-to-laughter", "truth-out"),
 "lost-and-found": ("countdown", "panic-to-joy", "found"),
 "talent-show": ("stage-fright", "nerves-to-pride", "standing-ovation"),
 "animal-friend": ("cute-surprise", "tenderness", "new-friend"),
 "secret-help": ("secret", "loneliness-to-gratitude", "helper-revealed"),
 "science-trick": ("impossible", "disbelief-to-amazement", "explained"),
 "competition": ("rivalry", "rivalry-to-respect", "shared-win"),
}
# title, archetype, location, cast, hook, problem, twist, payoff
EPISODES = [
 ("The Cake That Brought Him Friends","secret-help","home/street","biker gang + mother","cake lands on a biker's face","no one came to his birthday","angry biker calls his friends","bikers celebrate with him"),
 ("The Umbrella He Gave Away","kindness-chain","rainy bus stop","old lady, bus driver","Arham stands in rain holding an empty umbrella frame","he gave his umbrella to a stranger","each person he helped passes help on","a stranger returns with a bigger umbrella for both"),
 ("The Box That Ticked","mystery-object","school corridor","teacher, classmates","a locked box ticks in Arham's bag","everyone thinks it is dangerous","it is a wind-up music box for a shy girl","she plays it and the class sings"),
 ("Race to the Ice-Cream Truck","challenge-race","park path","rival kid, vendor","two kids sprint as the truck bell rings","Arham is slowest","he takes the shortcut through sprinklers","photo-finish, they share the last cone"),
 ("Kitten on the Ledge","rescue","apartment balcony","firefighter, neighbours","a kitten cries on a high ledge","ladder is too short","Arham uses a laundry basket on a rope","kitten lands safely in his hoodie"),
 ("The Cardboard Robot","invention","school fair","judges, rival inventor","Arham's robot falls apart on stage","everyone laughs at cardboard","it folds into a wheelchair ramp model","judges give it the kindness prize"),
 ("He Stole My Lunch?","misunderstanding","school cafeteria","best friend, lunch lady","Arham grabs his friend's lunchbox and runs","friend thinks he stole it","a bee was inside the lid","friend shares lunch, bee freed outside"),
 ("Grandma's Lost Glasses","lost-and-found","market","grandma, shopkeepers","grandma cannot read the bus sign, bus coming","glasses lost somewhere in market","Arham retraces every stall","glasses were on her head all along"),
 ("The Shy Singer","talent-show","school stage","music teacher, audience","Arham freezes holding a microphone","he forgot the song words","audience hums the tune for him","he sings his own made-up verse, ovation"),
 ("The Duckling Parade","animal-friend","pond path","ducklings, park keeper","five ducklings follow Arham in a line","mother duck is missing","he leads them by quacking with a toy","mother found, parade reaches pond"),
 ("Notes in the Locker","secret-help","school locker","new student","mystery notes appear in a new kid's locker","new kid eats lunch alone","Arham has been leaving welcome notes","new kid leaves a note back: best friend found"),
 ("Ice That Would Not Melt","science-trick","kitchen","cousin, aunt","Arham holds ice over a candle and it stays frozen","cousin says it is fake","salt and a metal spoon trick explained","cousin tries it and gasps"),
 ("The Kite Contest","competition","rooftop","rival, grandfather","two kites tangle high in the sky","rival cuts strings to win","Arham untangles both instead of cutting","both kites fly side by side, shared trophy"),
 ("The Last Slice","kindness-chain","pizza shop","hungry twins, owner","Arham gives away the last pizza slice","he waited all week for it","twins' mother owns the shop","owner brings a whole surprise pizza"),
 ("The Singing Kettle","mystery-object","grandma's kitchen","grandma, neighbour","a kettle whistles a tune by itself","no one touched it","steam through a toy flute Arham hid","grandma laughs and makes tea for street"),
 ("Paper Plane Championship","challenge-race","schoolyard","classmates, principal","a paper plane loops over the principal's head","Arham's plane will not fly straight","he folds it like a bird wing","it lands gently on principal's desk, he smiles"),
 ("Puppy in the Drain","rescue","street after rain","puppy, shopkeeper","whimpering comes from a storm drain","grate is too heavy","Arham lures puppy with a sausage on string","puppy shakes water on everyone"),
 ("The Umbrella Boat","invention","flooded lane","little sister, neighbours","Arham sails a toy in an upside-down umbrella","sister's doll is stranded across puddle","umbrella boat ferries dolls one by one","neighbours' kids join the ferry game"),
 ("The Wrong Backpack","misunderstanding","school gate","twin brothers","Arham runs off with someone else's backpack","owner chases him shouting","identical bags, Arham noticed a leaking bottle","they swap back and laugh"),
 ("The Missing Tooth","lost-and-found","playground","little sister, dentist neighbour","sister cries, her tooth fairy coin is gone","coin lost in the sand","Arham sieves sand with a kitchen strainer","coin found, sister buys him a sticker"),
 ("Magic Trick Gone Wrong","talent-show","birthday party","magician uncle, guests","Arham pulls a real rabbit from a hat","it was supposed to be a toy","rabbit escaped from neighbour's garden","rabbit returned, trick becomes legend"),
 ("The Slow Turtle Race","animal-friend","garden","turtle, impatient cousin","Arham cheers for the slowest turtle","cousin mocks it","turtle takes shortcut through lettuce","turtle wins, cousin feeds it"),
 ("The Invisible Helper","secret-help","apartment stairs","elderly neighbour","groceries appear at an old man's door daily","he thinks a ghost helps him","Arham carries them before school","old man teaches him chess in return"),
 ("Balloon That Lifts a Chair","science-trick","classroom","science teacher","a balloon lifts Arham's chair an inch","class says impossible","static electricity trick with hair and foil","teacher lets him demo for whole school"),
 ("Drawing Duel","competition","art class","rival artist, teacher","two drawings, one blank page left","rival hides Arham's colours","Arham draws with only a pencil","his sketch wins for emotion, they team up"),
 ("The Broken Swing","kindness-chain","playground","little kids, caretaker","Arham gives his swing turn away again and again","he never gets to swing","kids he helped fix the second swing","everyone swings together"),
 ("Whose Footprints?","mystery-object","snowy garden","sister, neighbour cat","tiny footprints circle the house","sister thinks a monster came","it was the cat with paint on paws","paw-print art framed on wall"),
 ("Relay of Kindness","challenge-race","school track","teammates, coach","Arham drops the baton in the relay","team will lose","he helps fallen rival up first","both teams finish together, crowd cheers"),
 ("Bird in the Classroom","rescue","classroom","teacher, classmates","a bird flies in and panics at windows","class screams","Arham opens curtains and dims lights","bird calms and flies out"),
 ("The Shoebox Cinema","invention","living room","family, neighbours","Arham projects shadows from a shoebox","TV is broken on movie night","phone torch + cut-out characters","whole street watches his shadow film"),
 ("He Broke the Vase?","misunderstanding","aunt's house","aunt, cousin","a vase shatters as Arham walks past","aunt thinks he broke it","cat knocked it, Arham shielded cousin","aunt buys unbreakable vase, cat forgiven"),
 ("The Lost Library Book","lost-and-found","library","librarian, friend","Arham owes a fine for a lost book","book nowhere at home","friend borrowed it weeks ago","librarian waives fine for honesty"),
 ("Dance Without Music","talent-show","street festival","street drummer","Arham dances in silence in a crowd","speaker battery died","drummer joins his rhythm","crowd claps the beat, festival saved"),
 ("Goat in the Garden","animal-friend","grandpa's garden","grandpa, goat","a goat eats grandpa's prize roses","grandpa is furious","goat escaped from a lonely pen","goat becomes garden mascot with own patch"),
 ("Homework Fairy","secret-help","classroom","struggling classmate","finished homework appears in a desk","classmate fears cheating blame","Arham left worked examples, not answers","classmate solves alone and thanks him"),
 ("Water That Bends","science-trick","bathroom sink","little brother","water stream bends toward Arham's balloon","brother thinks magic","static charge explained simply","brother bends water himself"),
 ("Bake-Off Brothers","competition","kitchen","older cousin, grandma judge","two cakes, one collapsed","Arham's cake sinks","he turns it into cake pops","both win: taste and creativity"),
 ("The Long Queue","kindness-chain","bakery","pregnant lady, baker","Arham lets everyone go before him","bread may sell out","baker saved him a loaf for kindness","queue applauds"),
 ("The Talking Doorbell","mystery-object","front door","delivery man, mother","doorbell rings with nobody there","mother thinks prank","wind chime + loose wire found","Arham fixes it with dad's tools"),
 ("Sack Race Surprise","challenge-race","school sports day","rival, coach","Arham hops backwards in sack race","everyone laughs","backwards hops are faster on wet grass","he wins and teaches rival"),
 ("Fish Out of Water","rescue","pond edge","fisherman, sister","a fish flops on the bank gasping","net is tangled","Arham cups water and guides it back","fish splashes thanks"),
 ("The Cardboard Castle","invention","backyard","neighbour kids","rain threatens Arham's cardboard castle","kids' play will be ruined","he waterproofs it with shower curtains","castle survives, play goes on"),
 ("The Stolen Kite String","misunderstanding","park","kite seller, friend","Arham cuts a stranger's kite string","stranger shouts at him","string was tangled round a child's neck","stranger apologises, buys both kites"),
 ("Grandpa's Medal","lost-and-found","attic","grandpa, mother","grandpa's medal missing before ceremony","attic full of boxes","Arham sorts boxes by year","medal in his old uniform pocket"),
 ("Whistle Concert","talent-show","school assembly","principal, choir","Arham whistles instead of singing","choir lost its soloist","his whistle carries the melody","principal asks for encore"),
 ("Horse That Feared Bridges","animal-friend","farm bridge","farmer, horse","a horse refuses to cross a bridge","cart stuck all morning","Arham walks backwards talking softly","horse follows him across"),
 ("Lunchbox Notes","secret-help","school cafeteria","shy girl, teacher","a girl finds jokes in her lunchbox daily","she thinks someone mocks her","Arham's mum packs extra jokes for her","girls' table invites Arham"),
 ("Egg Drop Challenge","science-trick","school roof","classmates, teacher","Arham drops an egg from the roof","class gasps","parachute of napkins slows it","egg survives, class cheers"),
 ("Spelling Bee Final","competition","school hall","rival speller, judge","final word, Arham freezes","rival smirks","he sounds it out like his mum taught","both spell it, shared trophy"),
 ("The Night the Lights Went","kindness-chain","whole street","neighbours, electrician","street goes dark, Arham lights candles door to door","everyone scared of dark","neighbours gather outside together","street party under stars"),
]
def fingerprint(ep):
    return {"archetype": ep[1], "location": ep[2], "hook_type": ARCHETYPES[ep[1]][0],
            "payoff_type": ARCHETYPES[ep[1]][2], "cast": ep[3]}
def repetition_risk(ep, history_eps):
    """0-100: how similar this episode is to recent ones. >60 = risky."""
    if not history_eps: return 0
    fp, worst = fingerprint(ep), 0
    for i, h in enumerate(history_eps[-10:]):
        hf = fingerprint(h); sim = sum(25 for k in fp if fp[k] == hf[k])
        sim = sim * (1.0 if i >= len(history_eps[-10:]) - 3 else 0.6)
        worst = max(worst, sim)
    return round(min(100, worst))
def plan_episodes(count=50):
    eps = list(EPISODES[:count]); out = []
    for i, ep in enumerate(eps, 1):
        out.append({"episode": i, "title": ep[0], "archetype": ep[1],
                    "hook_type": ARCHETYPES[ep[1]][0], "emotion": ARCHETYPES[ep[1]][1],
                    "location": ep[2], "cast": ep[3], "hook": ep[4], "problem": ep[5],
                    "twist": ep[6], "payoff": ep[7], "seconds": 60,
                    "repetition_risk": repetition_risk(ep, eps[:i-1])})
    return out
def episode_scenes(ep, name):
    title, arch, loc, cast, hook, problem, twist, payoff = ep
    hook_type, emotion, payoff_type = ARCHETYPES[arch]
    return [
     (f"HOOK ({hook_type}, middle shot first)", "Close-up on the moment", "Fast push-in, freeze",
      loc, [name, cast], f"Mid-action: {hook}. Everyone reacts. Nobody knows why yet.",
      [Dialogue(cast.split(',')[0].strip().title(), "Wait... what is happening?!", "shocked"),
       Dialogue(name, "Just watch.", "calm")], "WAIT. WHAT?!", "Hard cut + rewind"),
     ("REWIND — THE PROBLEM", "Wide, quiet", "Slow dolly in", loc, [name, cast],
      f"Earlier: {problem}. {name} sees it and decides to act.",
      [Dialogue(name, "I have to do something.", "determined")], "THE REAL PROBLEM", "Cut to attempt"),
     ("FIRST ATTEMPT FAILS", "Medium shot", "Handheld", loc, [name, cast],
      "His first try goes wrong. Doubt grows; the problem looks worse.",
      [Dialogue(cast.split(',')[0].strip().title(), "That will never work.", "doubting"),
       Dialogue(name, "One more try.", "stubborn")], "IT FAILED...", "Beat of silence"),
     ("THE TWIST", "Close-up on hands/face", "Slow zoom", loc, [name, cast],
      f"Then: {twist}. Faces change before anyone speaks.",
      [Dialogue(name, "There. That is it.", "quiet smile")], "WAIT. LOOK AT THAT", "Music swell"),
     ("HOOK IN CONTEXT", "Same angle as Scene 1", "Whip pan", loc, [name, cast],
      f"The hook moment repeats — now the audience understands: {hook}.",
      [Dialogue(cast.split(',')[0].strip().title(), "Now I understand!", "amazed")],
      "NOW WE KNOW WHY", "Warm light"),
     (f"PAYOFF ({payoff_type})", "Wide warm final frame", "Slow circle", loc, [name, cast],
      f"Payoff: {payoff}. Final frame echoes Scene 1, emotion flipped: {emotion}.",
      [Dialogue(name, "See? It worked out.", "happy")], "WOULD YOU HAVE WAITED?", "End on reveal, no outro"),
    ]

def generate(idea, fmt="hook-first", name=None, seconds=60, mem=None, episode=None):
    mem = mem or load_memory()
    mc = mem.get("main_character", {})
    name = name or mc.get("name", "Arham")
    hero = mc.get("description", "an 8-9 year old boy with messy black hair, blue hoodie and red sneakers")
    idea_c = clean(idea)
    is_birthday = bool(re.search(r"birthday|cake", idea_c, re.I)) and not episode
    ep = EPISODES[episode-1] if episode else None
    rows = birthday_scenes(name, hero) if is_birthday else (episode_scenes(ep, name) if ep else generic_scenes(idea_c, name, fmt))
    per = max(5, round(seconds / len(rows)))
    scenes = []
    for i, (beat, shot, camera, loc, chars, action, dialogues, caption, trans) in enumerate(rows, 1):
        dlg_text = " ".join(f"{d.speaker}: '{d.line}'" for d in dialogues)
        prompt = (f"3D Pixar-style cartoon, vertical 9:16, cinematic light, English audience. "
                  f"Same main character every scene (character sheet exact): {name}, {hero}. "
                  f"Location: {loc}. Action: {action} "
                  f"Each character speaks only their own exact English dialogue inside the clip "
                  f"with natural lip-sync, voice generated in-clip, no separate voiceover: {dlg_text} "
                  f"Only the speaking character's mouth moves; others listen and react. "
                  f"No subtitles, no text, no watermark, moving camera, expressive faces.")
        scenes.append(Scene(i, f"{(i-1)*per:02d}-{i*per:02d}s", beat, shot, camera, loc,
                            chars, action, dialogues, caption, trans, prompt))
    hook = {"shot": rows[0][5], "planted_question": "Why did he do that?",
            "why_audience_stops": "Damage/shock in second 1, reason hidden; viewer must stay for the why.",
            "payoff_scene": 4 if is_birthday else 4,
            "rule": mem.get("hook_rule", {}).get("description", "")}
    titles = ([ep[0], ep[0] + " | 1-Minute Story", "Wait For The End..."] if ep else
              ["He Threw His Birthday Cake on a Biker...", "Nobody Came to His Birthday. Then THIS Happened",
               "The Cake That Brought Him Friends"] if is_birthday else
              [f"Why Did {name} Do That?!", "Nobody Understood... Until the End",
               "They Were Angry. Then They Saw the Truth"])
    full = " ".join(s.action + " " + " ".join(d.line for d in s.dialogues) for s in scenes)
    sc = score_script(full + " hook why did dialogue", hook["shot"])
    taste = taste_summary(mem)
    return Script(titles[0], fmt, hook, f"{name}: {hero}", mem.get("audience", "English"),
                  scenes, "Would you have stopped him, or waited? Tell me honestly 👇",
                  sc, seconds, {"format_weights": taste["format_weights"][:3],
                                "liked": taste["liked"][:5], "notes": taste["notes"]}), titles

def render(script, titles):
    L = [f"# {script.title}", "",
         f"**Format:** {script.format} — {FORMATS.get(script.format,'')}",
         f"**Audience:** {script.audience} | **Main character (fixed, every story):** {script.character}",
         f"**Target:** {script.seconds}s vertical 9:16 | **Score:** {script.score['score']}/100",
         "", "## Title options"] + [f"{i}. {t}" for i, t in enumerate(titles, 1)] + [
         "", "## Hook design (hook-first, middle shot first)",
         f"- Hook shot: {script.hook['shot']}",
         f"- Question planted: {script.hook['planted_question']}",
         f"- Why audience stops: {script.hook['why_audience_stops']}",
         f"- Payoff: Scene {script.hook['payoff_scene']} (same shot, now with the reason)",
         f"- House rule: {script.hook['rule']}",
         "", "## Storyboard (scene by scene, dialogues)"]
    for s in script.scenes:
        L += [f"### Scene {s.n} [{s.time}] {s.beat}",
              f"- Shot: {s.shot} | Camera: {s.camera} | Location: {s.location}",
              f"- Characters: {', '.join(s.characters)}",
              f"- Action: {s.action}", "- Dialogues (voice inside clip, lip-sync):"]
        L += [f"  - {d.speaker} ({d.emotion}): \"{d.line}\"" for d in s.dialogues]
        L += [f"- Caption (≤7 words): {s.caption}", f"- Transition: {s.transition}",
              f"- Generation prompt: {s.prompt}", ""]
    L += ["## Pin comment", script.pin_comment, "", "## Taste applied from style memory",
          json.dumps(script.taste_applied, indent=2, ensure_ascii=False),
          "", "## Score checks", json.dumps(script.score, indent=2), "",
          "Rules: hook shot first; rewind then story; same 8-9yo main character sheet every scene; "
          "voice inside clip only; storyboard shown to creator before clips; no outro."]
    return "\n".join(L)

def main():
    p = argparse.ArgumentParser(prog="script-forge",
        description="Viral 3D cartoon Shorts storyboard writer with style memory")
    sub = p.add_subparsers(dest="cmd", required=True)
    for cmd in ("generate", "storyboard"):
        g = sub.add_parser(cmd); g.add_argument("idea")
        g.add_argument("--format", choices=FORMATS, default="hook-first")
        g.add_argument("--name"); g.add_argument("--seconds", type=int, default=60)
        g.add_argument("--episode", type=int, help="1-50 from the varied episode bank")
        g.add_argument("--out"); g.add_argument("--json", action="store_true")
    a = sub.add_parser("analyze"); a.add_argument("file")
    sub.add_parser("formats"); sub.add_parser("memory")
    pl = sub.add_parser("plan"); pl.add_argument("--count", type=int, default=50); pl.add_argument("--out")
    sub.add_parser("variety")
    ln = sub.add_parser("learn"); ln.add_argument("--like", default="")
    ln.add_argument("--dislike", default=""); ln.add_argument("--format", default="")
    ln.add_argument("--note", default="")
    args = p.parse_args()
    if args.cmd == "formats":
        for k, v in FORMATS.items(): print(f"{k}: {v}")
    elif args.cmd == "memory":
        print(json.dumps(taste_summary(load_memory()), indent=2, ensure_ascii=False))
    elif args.cmd == "learn":
        entry = learn(args.like, args.dislike, args.format, args.note)
        print("Learned:", json.dumps(entry, ensure_ascii=False))
        print(json.dumps(taste_summary(load_memory()), indent=2, ensure_ascii=False))
    elif args.cmd == "plan":
        plan = plan_episodes(min(args.count, 50))
        lines = ["# ScriptForge episode plan (60s each, variety-checked)", "",
                 "| # | Title | Type | Hook | Location | Payoff | Risk |", "|---|---|---|---|---|---|---|"]
        lines += [f"| {e['episode']} | {e['title']} | {e['archetype']} | {e['hook_type']} | {e['location']} | {e['payoff']} | {e['repetition_risk']} |" for e in plan]
        lines += ["", "## Full ideas"] + [f"**Ep {e['episode']} — {e['title']}** ({e['archetype']}, {e['location']}, cast: {e['cast']})\n- Hook: {e['hook']}\n- Problem: {e['problem']}\n- Twist: {e['twist']}\n- Payoff: {e['payoff']}\n" for e in plan]
        out = "\n".join(lines)
        if args.out: Path(args.out).write_text(out, encoding="utf-8"); print(f"Wrote {args.out}")
        else: print(out)
    elif args.cmd == "variety":
        plan = plan_episodes(50)
        from collections import Counter as C
        print(json.dumps({"episodes": len(plan), "archetypes": dict(C(e['archetype'] for e in plan)),
          "hook_types": dict(C(e['hook_type'] for e in plan)),
          "max_repetition_risk": max(e['repetition_risk'] for e in plan),
          "avg_repetition_risk": round(sum(e['repetition_risk'] for e in plan)/len(plan),1),
          "rule": "No archetype repeats within 3 episodes; risk>60 must be reworked (YouTube inauthentic-content policy)."}, indent=2))
    elif args.cmd == "analyze":
        text = Path(args.file).read_text(encoding="utf-8")
        print(json.dumps(score_script(text, text.splitlines()[0] if text else ""), indent=2))
    else:
        script, titles = generate(args.idea, args.format, args.name, args.seconds, episode=args.episode)
        out = json.dumps(asdict(script), indent=2, ensure_ascii=False) if args.json else render(script, titles)
        if args.out:
            Path(args.out).write_text(out, encoding="utf-8")
            print(f"Wrote {args.out} (score {script.score['score']}/100)")
        else:
            print(out)

if __name__ == "__main__":
    main()
