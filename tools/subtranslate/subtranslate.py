#!/usr/bin/env python3
"""SubTranslate: offline subtitle translation + light dubbing prototype.
Translation: Argos Translate (MIT) with downloadable language packages.
Dubbing: VoiceForge/Kokoro preset voice for target language, fitted per cue.
Usage:
  python3 subtranslate.py subs.srt --from en --to es -o subs.es.srt
  python3 subtranslate.py subs.srt --from en --to es -o subs.es.srt --dub dub.wav
  python3 subtranslate.py --install en es     # download language package once
Limits: quality below DeepL/Google; each language pair needs its package;
dub is one synthetic voice, no lip-sync, timing fitted by speed/padding.
"""
import argparse, os, re, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".venv-pkgs"))
os.environ.setdefault("ARGOS_PACKAGES_DIR", os.path.join(HERE, "models"))

VOICES = {"es": ("ef_dora","es"), "fr": ("ff_siwis","fr-fr"), "hi": ("hf_alpha","hi"),
          "it": ("if_sara","it"), "pt": ("pf_dora","pt-br"), "ja": ("jf_alpha","ja"),
          "zh": ("zf_xiaobei","cmn"), "en": ("af_heart","en-us")}

def parse_srt(path):
    text = open(path, encoding="utf-8").read().strip()
    cues = []
    for block in re.split(r"\n\s*\n", text):
        lines = block.strip().splitlines()
        if len(lines) < 2: continue
        timing = lines[1] if "-->" in lines[1] else lines[0]
        body = lines[2:] if "-->" in lines[1] else lines[1:]
        m = re.match(r"(\d+):(\d+):([\d,]+)\s*-->\s*(\d+):(\d+):([\d,]+)", timing)
        if not m: continue
        def sec(h,mi,s): return int(h)*3600+int(mi)*60+float(s.replace(",","."))
        cues.append((sec(*m.groups()[:3]), sec(*m.groups()[3:]), " ".join(body)))
    return cues

def fmt(t):
    return f"{int(t//3600):02d}:{int(t%3600//60):02d}:{t%60:06.3f}".replace(".", ",")

class Translator:
    """Direct CTranslate2 + SentencePiece over an Argos package (avoids stanza)."""
    def __init__(self, frm, to):
        pkg = os.path.join(HERE, "models", f"{frm}_{to}")
        if not os.path.isdir(os.path.join(pkg, "model")):
            raise SystemExit(f"language package {frm}->{to} not installed; run: --install {frm} {to}")
        import ctranslate2, sentencepiece as spm
        self.sp = spm.SentencePieceProcessor(model_file=os.path.join(pkg, "sentencepiece.model"))
        self.tr = ctranslate2.Translator(os.path.join(pkg, "model"), device="cpu")
    def translate(self, text):
        tokens = self.sp.encode(text, out_type=str)
        result = self.tr.translate_batch([tokens])
        return self.sp.decode(result[0].hypotheses[0])

def get_translator(frm, to):
    return Translator(frm, to)

def install(frm, to):
    import argostranslate.package
    argostranslate.package.update_package_index()
    pkgs = argostranslate.package.get_available_packages()
    pkg = next((p for p in pkgs if p.from_code == frm and p.to_code == to), None)
    if not pkg: raise SystemExit(f"no Argos package for {frm}->{to}")
    path = pkg.download()
    import zipfile
    dest = os.path.join(HERE, "models", f"{frm}_{to}")
    os.makedirs(dest, exist_ok=True)
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        prefix = names[0].split("/")[0] + "/" if "/" in names[0] else ""
        for n in names:
            rel = n[len(prefix):] if n.startswith(prefix) else n
            if not rel or rel.endswith("/"): continue
            target = os.path.join(dest, rel)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with z.open(n) as src, open(target, "wb") as dst: dst.write(src.read())
    print(f"installed {frm}->{to} to {dest}")

def dub(cues, lang, out):
    voice, klang = VOICES.get(lang, ("af_heart","en-us"))
    tmp = tempfile.mkdtemp(); parts = []
    total = cues[-1][1] if cues else 0
    for i,(s,e,text) in enumerate(cues):
        wav = os.path.join(tmp, f"cue{i}.wav")
        subprocess.run([sys.executable, os.path.join(HERE,"..","voiceforge","voiceforge.py"),
                        text, "-o", wav, "--voice", voice, "--lang", klang],
                       check=True, capture_output=True)
        r = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",wav],
                           capture_output=True, text=True)
        dur = float(r.stdout.strip() or 0); slot = max(0.5, e-s)
        fitted = os.path.join(tmp, f"fit{i}.wav")
        tempo = min(2.0, max(0.5, dur/slot)) if dur else 1.0
        subprocess.run(["ffmpeg","-y","-v","error","-i",wav,"-af",
                        f"atempo={tempo:.3f},apad=whole_dur={slot:.3f},atrim=0:{slot:.3f}",
                        "-ar","24000","-ac","1",fitted], check=True)
        parts.append((s, fitted))
    # place cues on a silent timeline
    inputs = []; filters = []
    for i,(s,f) in enumerate(parts):
        inputs += ["-i", f]
        filters.append(f"[{i}:a]adelay={int(s*1000)}:all=1[d{i}]")
    mix = "".join(f"[d{i}]" for i in range(len(parts))) + \
          f"amix=inputs={len(parts)}:normalize=0,atrim=0:{total:.3f}[a]"
    subprocess.run(["ffmpeg","-y","-v","error",*inputs,"-filter_complex",
                    ";".join(filters+[mix]),"-map","[a]",out], check=True)
    print(f"dub={out} cues={len(cues)} voice={voice}")

def main():
    p = argparse.ArgumentParser(description="SubTranslate offline subs + dub")
    p.add_argument("input", nargs="?"); p.add_argument("--from", dest="frm", default="en")
    p.add_argument("--to", default="es"); p.add_argument("-o","--output")
    p.add_argument("--dub"); p.add_argument("--install", nargs=2, metavar=("FROM","TO"))
    a = p.parse_args()
    if a.install: install(*a.install); return
    if not a.input: sys.exit("input .srt required")
    cues = parse_srt(a.input); tr = get_translator(a.frm, a.to)
    translated = [(s,e,tr.translate(text)) for s,e,text in cues]
    out = a.output or os.path.splitext(a.input)[0] + f".{a.to}.srt"
    with open(out,"w",encoding="utf-8") as f:
        for i,(s,e,text) in enumerate(translated,1):
            f.write(f"{i}\n{fmt(s)} --> {fmt(e)}\n{text}\n\n")
    print(f"cues={len(cues)} {a.frm}->{a.to} output={out}")
    for _,_,t in translated: print(" ", t)
    if a.dub: dub(translated, a.to, a.dub)

if __name__ == "__main__": main()
