# X14: ggml as the engine builds it (add_subdirectory of the pinned llama.cpp checkout), AVX2 baseline.
cmake_minimum_required(VERSION 3.16)
project(x14_ggml C CXX)
set(L /home/USER/ai-speed-testing/strata-compare/strata/third_party/llama.cpp)
add_subdirectory(${L}/ggml ${CMAKE_BINARY_DIR}/ggml EXCLUDE_FROM_ALL)
