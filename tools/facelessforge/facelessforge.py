#!/usr/bin/env python3
"""FacelessForge: script -> faceless vertical Short.
Voice: VoiceForge/Kokoro (Apache-2.0). Visuals: user-supplied images/clips,
or locally generated gradient title cards (PIL). No stock scraping.
Captions burned from script timing (word rate matched to voice duration).
Usage: python3 facelessforge.py --script script.txt -o short.mp4
       [--images a.jpg b.jpg] [--title "HOOK TEXT"] [--voice af_heart]
"""
import argparse, os, subprocess, sys, tempfile, textwrap
HERE = os.path.dirname(os.path.abspath(__file__))
from PIL import Image, ImageDraw, ImageFont

def run(cmd): subprocess.run(cmd, check=True)
def duration(path):
    r = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",path],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)
def ts(t): return f"{int(t//3600)}:{int(t%3600//60):02d}:{t%60:05.2f}"
def font(size):
    for f in ["/usr/share/fonts/truetype/noto/NotoSansDisplay-Black.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]:
        if os.path.exists(f): return ImageFont.truetype(f, size)
    return ImageFont.load_default()

PALETTES = [((18,24,60),(90,30,120)), ((10,50,60),(20,120,90)), ((70,20,20),(160,80,20)),
            ((25,25,25),(90,90,110)), ((15,40,90),(30,140,180))]

def card(text, idx, out):
    W,H = 1080,1920; c1,c2 = PALETTES[idx % len(PALETTES)]
    img = Image.new("RGB",(W,H))
    px = img.load()
    for y in range(H):
        t = y/H; row = tuple(int(c1[i]+(c2[i]-c1[i])*t) for i in range(3))
        for x in range(0,W,8):
            for dx in range(8): px[x+dx,y] = row
    d = ImageDraw.Draw(img); f = font(84)
    lines = textwrap.wrap(text, width=16)[:6]
    th = len(lines)*105; y = (H-th)//2
    for line in lines:
        w = d.textlength(line, font=f)
        d.text(((W-w)/2+4,y+4), line, font=f, fill=(0,0,0))
        d.text(((W-w)/2,y), line, font=f, fill=(255,255,255)); y += 105
    img.save(out)

def main():
    p = argparse.ArgumentParser(description="FacelessForge script->Short")
    p.add_argument("--script", required=True); p.add_argument("-o","--output", default="faceless.mp4")
    p.add_argument("--images", nargs="*", default=[]); p.add_argument("--title")
    p.add_argument("--voice", default="af_heart")
    a = p.parse_args()
    script = open(a.script).read().strip()
    sentences = [s.strip() for s in script.replace("\n"," ").split(".") if s.strip()]
    tmp = tempfile.mkdtemp(); voice = os.path.join(tmp,"voice.wav")
    run([sys.executable, os.path.join(HERE,"..","voiceforge","voiceforge.py"), script,
         "-o", voice, "--voice", a.voice])
    total = duration(voice); per = total/max(1,len(sentences))
    scenes = []
    for i, s in enumerate(sentences):
        img = os.path.join(tmp, f"scene{i}.jpg")
        if a.images:
            src = Image.open(a.images[i % len(a.images)]).convert("RGB")
            src.thumbnail((1080,1920)); bg = Image.new("RGB",(1080,1920),(10,10,10))
            bg.paste(src, ((1080-src.width)//2,(1920-src.height)//2)); bg.save(img)
        else:
            card(a.title if i==0 and a.title else s, i, img)
        scenes.append(img)
    listf = os.path.join(tmp,"list.txt")
    with open(listf,"w") as f:
        for img in scenes: f.write(f"file '{img}'\nduration {per:.3f}\n")
        f.write(f"file '{scenes[-1]}'\n")
    # captions: distribute words evenly over voice duration
    words = script.split(); wps = total/max(1,len(words)); lines=[]
    for i in range(0,len(words),4):
        g = words[i:i+4]; s = i*wps; e = min(total,(i+len(g))*wps)
        lines.append(f"Dialogue: 0,{ts(s)},{ts(max(e,s+0.4))},Default,,0,0,0,,{' '.join(g)}")
    ass = os.path.join(tmp,"c.ass")
    open(ass,"w").write("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\n\n[V4+ Styles]\n"
      "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
      "Style: Default,Arial,54,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,3,1,2,40,40,300,1\n\n"
      "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n" + "\n".join(lines)+"\n")
    esc = ass.replace(":","\\:").replace("'","\\'")
    run(["ffmpeg","-y","-v","error","-f","concat","-safe","0","-i",listf,"-i",voice,
         "-vf",f"fps=30,ass='{esc}'","-c:v","libx264","-preset","veryfast","-c:a","aac",
         "-shortest",a.output])
    print(f"output={a.output} duration={duration(a.output):.1f}s scenes={len(scenes)} words={len(words)}")

if __name__ == "__main__": main()
