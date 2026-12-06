"""Print the words spoken in a video, so we can check the voices without listening.
Usage: py -3.12 hear.py out/ep001/final.mp4
"""
import subprocess, sys, tempfile, os, wave
import numpy as np
from faster_whisper import WhisperModel

src = sys.argv[1]
tmp = os.path.join(tempfile.mkdtemp(), "a.wav")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-ac", "1", "-ar", "16000", tmp], check=True)
with wave.open(tmp) as w:
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
print(f"sound level: {20*np.log10(np.sqrt((x**2).mean())+1e-9):.1f} dB (silence would be below -60)")
segs, _ = WhisperModel("small").transcribe(x, language="en")
for s in segs:
    print(f"{s.start:5.1f}s  {s.text.strip()}")
