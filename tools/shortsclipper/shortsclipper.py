#!/usr/bin/env python3
"""ShortsClipper: long video -> vertical 1080x1920 Shorts clips.
Scores candidate windows by speech density (faster-whisper words) + audio
energy, cuts top clips, centre-crop/reframe to 9:16 (or blurred-bg fit),
burns simple captions. Clean-room prototype.
Usage: python3 shortsclipper.py long.mp4 --out-dir clips/ [--clips 3]
       [--length 35] [--fit crop|blur] [--model small]
"""
import argparse, json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "caption-timing", ".venv-pkgs"))

def run(cmd): subprocess.run(cmd, check=True)
def duration(path):
    r = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",path],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)
def ts(t): return f"{int(t//3600)}:{int(t%3600//60):02d}:{t%60:05.2f}"

def transcribe(video, model_name):
    import numpy as np
    from faster_whisper import WhisperModel
    wav = os.path.join(tempfile.mkdtemp(), "a.wav")
    run(["ffmpeg","-y","-v","error","-i",video,"-vn","-ac","1","-ar","16000","-f","s16le",wav])
    audio = np.frombuffer(open(wav,"rb").read(), dtype=np.int16).astype(np.float32)/32768.0
    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    segments,_ = model.transcribe(audio, language="en", word_timestamps=True, vad_filter=True)
    words = []
    for seg in segments:
        for w in (seg.words or []):
            if w.word.strip(): words.append((w.start, w.end, w.word.strip()))
    return words, audio

def pick_windows(words, audio, total, length, n):
    import numpy as np
    sr = 16000; cands = []
    starts = [w[0] for w in words] or [0]
    for s in range(0, max(1, int(total-length)+1), 5):
        e = s + length
        nw = sum(1 for w in words if s <= w[0] < e)
        seg = audio[int(s*sr):int(e*sr)]
        energy = float(np.sqrt(np.mean(seg**2))) if len(seg) else 0
        hook = sum(1 for w in words if s <= w[0] < s+3)
        cands.append((nw + hook*3 + energy*200, s, e, nw))
    cands.sort(reverse=True); chosen = []
    for score, s, e, nw in cands:
        if all(abs(s-c[1]) >= length for c in chosen):
            chosen.append((score, s, e, nw))
        if len(chosen) >= n: break
    return sorted(chosen, key=lambda c: c[1])

def make_clip(src, start, length, words, out, fit):
    tmp = tempfile.mkdtemp(); ass = os.path.join(tmp, "c.ass")
    local = [(s-start, e-start, w) for s, e, w in words if start <= s < start+length]
    lines = []
    for i in range(0, len(local), 4):
        g = local[i:i+4]
        lines.append(f"Dialogue: 0,{ts(g[0][0])},{ts(max(g[-1][1],g[0][0]+0.4))},Default,,0,0,0,,"
                     + " ".join(w for _,_,w in g))
    header = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\n\n[V4+ Styles]\n"
      "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
      "Style: Default,Arial,54,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,3,1,2,40,40,360,1\n\n"
      "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    open(ass, "w").write(header + "\n".join(lines) + "\n")
    esc = ass.replace(":", "\\:").replace("'", "\\'")
    if fit == "blur":
        vf = (f"[0:v]split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,"
              f"crop=1080:1920,boxblur=20:5[bg];[b]scale=1080:-2[fg];"
              f"[bg][fg]overlay=(W-w)/2:(H-h)/2,ass='{esc}'[v]")
        run(["ffmpeg","-y","-v","error","-ss",str(start),"-t",str(length),"-i",src,
             "-filter_complex",vf,"-map","[v]","-map","0:a","-preset","veryfast",out])
    else:
        vf = f"crop=ih*9/16:ih,scale=1080:1920,ass='{esc}'"
        run(["ffmpeg","-y","-v","error","-ss",str(start),"-t",str(length),"-i",src,
             "-vf",vf,"-preset","veryfast","-c:a","aac",out])

def main():
    p = argparse.ArgumentParser(description="ShortsClipper long->Shorts")
    p.add_argument("input"); p.add_argument("--out-dir", default="clips")
    p.add_argument("--clips", type=int, default=3); p.add_argument("--length", type=float, default=35)
    p.add_argument("--fit", choices=["crop","blur"], default="crop"); p.add_argument("--model", default="small")
    a = p.parse_args(); os.makedirs(a.out_dir, exist_ok=True)
    total = duration(a.input); length = min(a.length, total)
    words, audio = transcribe(a.input, a.model)
    windows = pick_windows(words, audio, total, length, a.clips)
    report = []
    for i,(score,s,e,nw) in enumerate(windows, 1):
        out = os.path.join(a.out_dir, f"short-{i}.mp4")
        make_clip(a.input, s, length, words, out, a.fit)
        hook = " ".join(w for ws,_,w in words if s <= ws < s+6)
        report.append({"clip": out, "start": s, "end": e, "words": nw,
                       "score": round(score,1), "hook_text": hook})
        print(f"clip={out} start={s}s words={nw} hook={hook!r}")
    json.dump(report, open(os.path.join(a.out_dir,"report.json"),"w"), indent=2)
    print(f"total_in={total:.1f}s clips={len(report)}")

if __name__ == "__main__": main()
