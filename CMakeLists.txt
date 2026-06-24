cmake_minimum_required(VERSION 3.10)
project(nam_airoha_ref VERSION 0.1.0 LANGUAGES CXX)

# Float NAM A2 reference for vendor (AIROHA / HiFi5) integration + optimization.
# This IS the upstream NeuralAmpModelerCore (carved, filesystem-free, gnu++17,
# A2 fast path on). The vendor optimizes for their platform — SIMD, scheduling,
# memory, AND the number format / quantization. Correctness = match the golden.
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS ON)            # -> -std=gnu++17

set(ROOT ${CMAKE_CURRENT_SOURCE_DIR})
file(GLOB_RECURSE NAM_SRC ${ROOT}/core/NAM/*.cpp)

# Eigen is a public header-only dependency, intentionally NOT vendored (large).
# Supply any Eigen 3.4+ tree:  cmake -S . -B build -DEIGEN_DIR=/path/to/eigen
# (a directory containing Eigen/Dense). Get it from https://eigen.tuxfamily.org .
set(EIGEN_DIR "" CACHE PATH "Path to an Eigen 3.4+ include tree (contains Eigen/Dense)")
if(NOT EIGEN_DIR OR NOT EXISTS "${EIGEN_DIR}/Eigen/Dense")
  message(FATAL_ERROR "Eigen not found. Pass -DEIGEN_DIR=/path/to/eigen (3.4+, dir with Eigen/Dense).")
endif()

include_directories(${ROOT}/core)
include_directories(${ROOT}/core/Dependencies/nlohmann)
include_directories(${EIGEN_DIR})

add_executable(nam_ref test/main.cpp ${NAM_SRC})
target_compile_definitions(nam_ref PRIVATE NAM_ENABLE_A2_FAST)
target_compile_options(nam_ref PRIVATE -O2)
