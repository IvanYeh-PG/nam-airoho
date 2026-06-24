// NAM A2 float reference harness (AIROHA / HiFi5).
//
//   render : ./nam_ref render <model.nam> <in.f32> <out.txt> [block=32]
//            load .nam (in-memory, filesystem-free), process, write one float/line.
//   bench  : ./nam_ref bench  <model.nam> [blocks=4096] [block=32]
//            measure per-block cost over N blocks.
//
// The library stays filesystem-free: the harness reads model bytes (on-target
// this becomes a flash C-array) and hands the JSON to get_dsp(). 44.1 kHz.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <string>
#include <fstream>
#include <iterator>
#include <algorithm>
#include <chrono>

#include "json.hpp"
#include "NAM/get_dsp.h"

static std::unique_ptr<nam::DSP> load(const char* path) {
  std::ifstream mf(path, std::ios::binary);
  if (!mf) { std::fprintf(stderr, "cannot open model %s\n", path); return nullptr; }
  std::string txt((std::istreambuf_iterator<char>(mf)), std::istreambuf_iterator<char>());
  nlohmann::json j = nlohmann::json::parse(txt);
  return nam::get_dsp(j);                       // in-memory, filesystem-free
}

static std::vector<float> read_f32(const char* path) {
  std::ifstream fin(path, std::ios::binary);
  if (!fin) { std::fprintf(stderr, "cannot open input %s\n", path); std::exit(1); }
  fin.seekg(0, std::ios::end); const std::streamsize bytes = fin.tellg(); fin.seekg(0);
  const size_t N = static_cast<size_t>(bytes) / sizeof(float);
  std::vector<float> v(N);
  fin.read(reinterpret_cast<char*>(v.data()), static_cast<std::streamsize>(N * sizeof(float)));
  return v;
}

static int render(const char* model, const char* inpath, const char* outpath, int block) {
  auto m = load(model); if (!m) return 1;
  m->Reset(44100.0, block);
  m->prewarm();
  std::vector<float> in = read_f32(inpath);
  const size_t N = in.size();

  std::vector<NAM_SAMPLE> ib(block, 0), ob(block, 0);
  NAM_SAMPLE* ip[1] = {ib.data()};
  NAM_SAMPLE* op[1] = {ob.data()};

  std::ofstream fo(outpath);
  if (!fo) { std::fprintf(stderr, "cannot write %s\n", outpath); return 1; }
  for (size_t pos = 0; pos < N; pos += static_cast<size_t>(block)) {
    const int n = static_cast<int>(std::min(static_cast<size_t>(block), N - pos));
    for (int i = 0; i < n; i++) ib[i] = static_cast<NAM_SAMPLE>(in[pos + i]);
    for (int i = n; i < block; i++) ib[i] = 0;
    m->process(ip, op, n);
    for (int i = 0; i < n; i++) fo << (float)ob[i] << "\n";
  }
  std::fprintf(stderr, "rendered %zu samples -> %s (block=%d, SR=44100)\n", N, outpath, block);
  return 0;
}

static int bench(const char* model, int blocks, int block) {
  auto m = load(model); if (!m) return 1;
  m->Reset(44100.0, block);
  m->prewarm();
  std::vector<NAM_SAMPLE> ib(block, 0.1), ob(block, 0);
  NAM_SAMPLE* ip[1] = {ib.data()};
  NAM_SAMPLE* op[1] = {ob.data()};
  for (int b = 0; b < 32; b++) m->process(ip, op, block);   // warm

  auto t0 = std::chrono::high_resolution_clock::now();
  for (int b = 0; b < blocks; b++) m->process(ip, op, block);
  auto t1 = std::chrono::high_resolution_clock::now();
  double ns = std::chrono::duration<double, std::nano>(t1 - t0).count() / blocks;
  std::printf("nam float core: %.1f ns/block (host) over %d blocks of %d\n", ns, blocks, block);
  std::printf("realtime budget @44.1kHz = cpu_hz * %d / 44100 cycles/block\n", block);
  std::printf("  (wire bench/now_cycles.h to HiFi5 CCOUNT for on-target cycles)\n");
  return 0;
}

int main(int argc, char** argv) {
  if (argc >= 5 && !strcmp(argv[1], "render"))
    return render(argv[2], argv[3], argv[4], argc >= 6 ? atoi(argv[5]) : 32);
  if (argc >= 3 && !strcmp(argv[1], "bench"))
    return bench(argv[2], argc >= 4 ? atoi(argv[3]) : 4096, argc >= 5 ? atoi(argv[4]) : 32);
  std::fprintf(stderr,
    "usage:\n"
    "  %s render <model.nam> <in.f32> <out.txt> [block=32]\n"
    "  %s bench  <model.nam> [blocks=4096] [block=32]\n", argv[0], argv[0]);
  return 2;
}
