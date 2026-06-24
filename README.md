# NAM A2 — AIROHA / HiFi5 integration & optimization package

The **NAM A2 neural amp** as a clean, source-faithful **float** reference for the
vendor (AIROHA) to integrate and optimize on **Cadence Tensilica HiFi5**.

**Division of labor:** PG ships a correct, understandable reference + a
correctness gate. **The vendor does all the optimization** — SIMD, instruction
scheduling, memory placement, **and the number format / quantization**. We do not
pre-quantize or pre-optimize for the platform; the vendor knows HiFi5 best
(lane widths, FP-unit config, their own quantization tooling).

> **`core/` IS the upstream NeuralAmpModelerCore** (carved: filesystem-free,
> gnu++17, A2 fast path). MIT-licensed — no PG IP in the engine. The vendor can
> cross-reference the public `sdatkinson/NeuralAmpModelerCore`.
>
> **The model is a THROWAWAY — architecture only, ZERO PG tone.**
> `model/a2_throwaway_44k.nam` keeps the real A2-slim *network shape* (3-channel,
> 23-layer gated WaveNet, the public A2 dilation schedule) with random weights.
> It is not a PG amp. PG's trained tone never ships in this package.

## What's here

| Path | Purpose |
|---|---|
| `core/NAM/` | The NAM float engine (carved upstream core). **The reference algorithm.** |
| `core/Dependencies/nlohmann/json.hpp` | In-memory model loader (no filesystem) |
| `model/a2_throwaway_44k.nam` | Throwaway model — A2-slim architecture, random weights |
| `model/gen_throwaway_nam.py` | Regenerates the throwaway (architecture from a ref .nam, random weights) |
| `test/main.cpp` | `render` (produce output) + `bench` (per-block cost) harness |
| `bench/now_cycles.h` | Cycle-counter hook — **wire to HiFi5 CCOUNT** |
| `verify/compare.py` | SNR / correlation / max-error / error-independence (PG's vendor tool) |
| `verify/gen_golden.sh`, `verify/make_inputs.py` | Regenerate golden vectors from the reference |
| `verify/golden/` | Golden `*.f32` inputs + `*.txt` reference outputs |
| `CMakeLists.txt` | Desktop build; vendor swaps in their toolchain |

## Signal contract

- **Sample rate** 44100 Hz (no resampler around the model)
- **Block size** 32 samples (firmware framing; harness default)
- **Format** 32-bit float in/out, mono, 100% wet (the amp *replaces* the preamp)
- **Architecture** 3 channels, 23 layers, kernel 6 (two layers 15), dilations
  `1,3,7,17,41,101,239` (×3 blocks) + a `1,13` block; 16-tap linear head
- **Model load** in-memory `get_dsp(json)` — filesystem-free; on-target the `.nam`
  bytes become a flash array

## Build / render / verify

```bash
# build (point -DEIGEN_DIR at any Eigen 3.4+ tree; defaults to the in-repo copy)
cmake -S . -B build-cmake -DCMAKE_BUILD_TYPE=Release
cmake --build build-cmake -j

# (re)render golden from the throwaway model
bash verify/gen_golden.sh

# per-block cost (wire now_cycles.h to CCOUNT for on-target cycles)
build-cmake/nam_ref bench model/a2_throwaway_44k.nam

# vendor flow: render with YOUR optimized HiFi5 build, then compare to golden
build-cmake/nam_ref render model/a2_throwaway_44k.nam \
    verify/golden/sine_1000Hz.f32 verify/porting/sine_1000Hz.txt 32
python3 verify/compare.py verify/porting/sine_1000Hz.txt \
    verify/golden/sine_1000Hz.txt verify/result/sine_1000Hz.png
```

### Pass / fail (cross-platform, from PG's vendor suite)

| Metric | Threshold |
|---|---|
| Max error | ≤ 0.01 |
| Correlation | ≥ 0.95 |
| Error independence | ≤ 0.1 |

If the vendor quantizes (int16/int8 for throughput), correlation stays well above
0.95 for a faithful port; max-error widens with bit-depth — that trade is the
vendor's call against these thresholds.

## Eigen

Header-only, public, **not vendored** (large). Build against any Eigen 3.4+
(https://eigen.tuxfamily.org): `-DEIGEN_DIR=/path/to/eigen`. Pin your own.

## Benchmarks we need back

Per 32-sample block at 44.1 kHz (`budget = cpu_hz * 32 / 44100` cycles/block):

| Measurement | Cycles/block | Notes |
|---|---|---|
| `process()` full (float) | | baseline before vendor opt |
| `process()` full (vendor-optimized) | | the headline number |
| % of one HiFi5 core @ <clock> | | realtime feasibility |
| If quantized: format + correlation | | what trade was made |

Plus weight + working-memory footprint and where hot buffers were placed.

## The one open hardware question

**Does AIROHA's HiFi5 config include the floating-point vector unit?** HiFi5 is
fixed-point-first; FP is optional. If present, the float reference can deploy
as-is and the vendor optimizes float SIMD. If absent, float is emulated
(unusable for realtime) and the vendor quantizes to fixed-point — their choice of
format, validated against the golden above. Either way this package is the right
starting point; this answer just tells the vendor where to begin.

## License

The engine under `core/NAM/` is the upstream NeuralAmpModelerCore, MIT-licensed
(see `LICENSE`). The harness, build, throwaway model, and verification scripts
are provided by Positive Grid for this evaluation.
