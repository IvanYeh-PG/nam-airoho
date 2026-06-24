#!/usr/bin/env python3
"""
Build raw float32 mono test inputs (.f32) for the reference harness.

Sources (44.1 kHz, no resample):
  - sweep  : synthesized 20->20000 Hz log sweep, 2 s
  - noise  : white noise, 1 s (seeded)
  - sine   : 1 kHz, 1 s
  - guitar : optional. Set GUITAR_WAV=/path/to/guitar_di.wav (16-bit mono 44.1k)
             to add a real-signal vector; skipped if unset/unreadable.

Writes into verify/golden/ next to this script's parent.
"""
import os, struct, wave, math, random

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "golden")
os.makedirs(OUT, exist_ok=True)
SR = 44100

def write_f32(name, samples):
    path = os.path.join(OUT, name + ".f32")
    with open(path, "wb") as f:
        f.write(struct.pack("<%df" % len(samples), *samples))
    print("wrote", path, len(samples), "samples")

# optional real-signal vector: GUITAR_WAV=/path/to/16-bit-mono-44.1k.wav
guitar_src = os.environ.get("GUITAR_WAV")
if guitar_src:
    try:
        w = wave.open(guitar_src, "rb")
        nch, sw, fr, nfr = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(nfr); w.close()
        assert sw == 2, "expected 16-bit PCM wav (stdlib wave can't read float wav)"
        cnt = len(raw) // 2
        ints = struct.unpack("<%dh" % cnt, raw)
        mono = [ints[i*nch] / 32768.0 for i in range(cnt // nch)]
        if fr != SR:
            print("WARN guitar wav is", fr, "Hz, expected", SR)
        write_f32("guitar_dry", mono[:SR*2])  # cap 2 s
    except Exception as e:
        print("(skipping GUITAR_WAV:", type(e).__name__, e, ")")
else:
    print("(no GUITAR_WAV set — using synthetic vectors only)")

# log sweep 20->20000 Hz, 2 s
N = SR * 2
f0, f1 = 20.0, 20000.0
K = N / math.log(f1 / f0)
sweep = [0.5 * math.sin(2*math.pi * f0 * K / SR * (math.exp(n/K) - 1)) for n in range(N)]
write_f32("sweep_log_20_20000Hz", sweep)

# white noise 1 s
random.seed(42)
write_f32("white_noise", [random.uniform(-0.3, 0.3) for _ in range(SR)])

# 1 kHz sine 1 s
write_f32("sine_1000Hz", [0.5 * math.sin(2*math.pi*1000.0*n/SR) for n in range(SR)])
