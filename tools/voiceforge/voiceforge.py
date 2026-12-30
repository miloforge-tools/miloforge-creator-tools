#!/usr/bin/env python3
"""VoiceForge: commercial voiceover with Kokoro (Apache-2.0), no voice cloning.
Usage: python3 voiceforge.py "Your script" -o out.wav [--voice af_heart] [--speed 1.0] [--lang en-us]
Voices are synthetic preset voices from the Kokoro model; nobody's real voice is copied.
"""
import argparse, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".venv-pkgs"))

def main():
    p = argparse.ArgumentParser(description="VoiceForge Kokoro TTS")
    p.add_argument("text", nargs="?", help="text to speak (or use --file)")
    p.add_argument("--file", help="read script from text file")
    p.add_argument("-o", "--output", default="voiceforge.wav")
    p.add_argument("--voice", default="af_heart")
    p.add_argument("--speed", type=float, default=1.0)
    p.add_argument("--lang", default="en-us")
    p.add_argument("--list-voices", action="store_true")
    a = p.parse_args()
    from kokoro_onnx import Kokoro
    kokoro = Kokoro(os.path.join(HERE, "models/kokoro-v1.0.onnx"),
                    os.path.join(HERE, "models/voices-v1.0.bin"))
    if a.list_voices:
        print("\n".join(sorted(kokoro.get_voices()))); return
    text = open(a.file).read().strip() if a.file else (a.text or "")
    if not text: sys.exit("no text given")
    samples, sr = kokoro.create(text, voice=a.voice, speed=a.speed, lang=a.lang)
    import soundfile as sf
    wav = a.output if a.output.lower().endswith(".wav") else a.output + ".tmp.wav"
    sf.write(wav, samples, sr)
    if wav != a.output:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", wav, a.output], check=True)
        os.remove(wav)
    print(f"output={a.output} duration={len(samples)/sr:.2f}s sample_rate={sr} voice={a.voice} chars={len(text)}")

if __name__ == "__main__": main()
