#!/usr/bin/env python3
"""CaptionPop: animated word-by-word pop captions + silence cutting.
Pipeline: ffmpeg silencedetect -> cut long silences -> faster-whisper word
timings on the cut video -> ASS karaoke highlight with pop scale -> burn.
Usage: python3 captionpop.py input.mp4 [-o output.mp4] [--no-silence-cut]
       [--silence-db -35] [--min-silence 0.6] [--words-per-line 3] [--model small]
"""
import argparse, os, re, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "caption-timing", ".venv-pkgs"))

def run(cmd): subprocess.run(cmd, check=True)
def duration(path):
    r = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",path],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)
def ts(t):
    return f"{int(t//3600)}:{int(t%3600//60):02d}:{t%60:05.2f}"

def silence_cut(src, dst, db, min_sil):
    r = subprocess.run(["ffmpeg","-i",src,"-af",f"silencedetect=noise={db}dB:d={min_sil}","-f","null","-"],
                       capture_output=True, text=True)
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    total = duration(src); keep = []; cur = 0.0
    for s, e in zip(starts, ends):
        if s > cur + 0.05: keep.append((cur, s))
        cur = max(cur, e)
    if cur < total - 0.05: keep.append((cur, total))
    if not keep or len(keep) == 1 and keep[0][0] == 0 and abs(keep[0][1]-total) < 0.1:
        run(["ffmpeg","-y","-v","error","-i",src,"-c","copy",dst]); return 0
    parts = []
    for i,(s,e) in enumerate(keep):
        parts.append(f"[0:v]trim={s:.3f}:{e:.3f},setpts=PTS-STARTPTS[v{i}];"
                     f"[0:a]atrim={s:.3f}:{e:.3f},asetpts=PTS-STARTPTS[a{i}]")
    fc = ";".join(parts) + ";" + "".join(f"[v{i}][a{i}]" for i in range(len(keep))) + \
         f"concat=n={len(keep)}:v=1:a=1[v][a]"
    run(["ffmpeg","-y","-v","error","-i",src,"-filter_complex",fc,"-map","[v]","-map","[a]",
         "-preset","veryfast",dst])
    return len(starts)

def transcribe_words(video, model_name, language):
    import numpy as np
    from faster_whisper import WhisperModel
    wav = os.path.join(tempfile.mkdtemp(), "a.wav")
    run(["ffmpeg","-y","-v","error","-i",video,"-vn","-ac","1","-ar","16000","-f","s16le",wav])
    audio = np.frombuffer(open(wav,"rb").read(), dtype=np.int16).astype(np.float32)/32768.0
    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    segments,_ = model.transcribe(audio, language=language, word_timestamps=True, vad_filter=True)
    words = []
    for seg in segments:
        for w in (seg.words or []):
            if w.word.strip(): words.append((w.start, w.end, w.word.strip()))
    return words

def make_ass(words, path, per_line, font_size):
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Pop,Arial,{font_size},&H0000FFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,3,1,2,40,40,420,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    for i in range(0, len(words), per_line):
        g = words[i:i+per_line]; start = g[0][0]
        parts = []
        for s, e, w in g:
            k = max(1, int(round((e-s)*100)))
            parts.append(f"{{\\k{k}\\fscx115\\fscy115}}{w}{{\\fscx100\\fscy100}}")
        lines.append(f"Dialogue: 0,{ts(start)},{ts(max(g[-1][1], start+0.4))},Pop,,0,0,0,,{' '.join(parts)}")
    open(path, "w").write(header + "\n".join(lines) + "\n")

def main():
    p = argparse.ArgumentParser(description="CaptionPop animated captions + silence cut")
    p.add_argument("input"); p.add_argument("-o","--output")
    p.add_argument("--no-silence-cut", action="store_true")
    p.add_argument("--silence-db", type=float, default=-35)
    p.add_argument("--min-silence", type=float, default=0.6)
    p.add_argument("--words-per-line", type=int, default=3)
    p.add_argument("--font-size", type=int, default=64)
    p.add_argument("--model", default="small"); p.add_argument("--language", default="en")
    a = p.parse_args()
    out = a.output or os.path.splitext(a.input)[0] + ".captionpop.mp4"
    tmp = tempfile.mkdtemp(); cut = os.path.join(tmp, "cut.mp4"); src = a.input; n = 0
    if not a.no_silence_cut:
        n = silence_cut(a.input, cut, a.silence_db, a.min_silence); src = cut
    words = transcribe_words(src, a.model, a.language)
    if not words: sys.exit("No speech found")
    ass = os.path.join(tmp, "pop.ass"); make_ass(words, ass, a.words_per_line, a.font_size)
    esc = ass.replace(":", "\\:").replace("'", "\\'")
    run(["ffmpeg","-y","-v","error","-i",src,"-vf",f"ass='{esc}'","-preset","veryfast","-c:a","copy",out])
    print(f"silences_cut={n} words={len(words)} in={duration(a.input):.1f}s out={duration(out):.1f}s output={out}")

if __name__ == "__main__": main()
