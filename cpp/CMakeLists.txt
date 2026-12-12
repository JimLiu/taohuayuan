cmake_minimum_required(VERSION 3.16)
project(PeachSpring LANGUAGES CXX)
find_package(Threads REQUIRED)
add_executable(modu src/movie.cpp)
add_executable(check-pose tools/check.cpp)
foreach(target modu check-pose)
    target_compile_features(${target} PRIVATE cxx_std_17)
    target_compile_options(${target} PRIVATE
        $<$<CXX_COMPILER_ID:Clang,AppleClang,GNU>:-Wall;-Wextra;-pedantic>)
endforeach()
target_compile_options(modu PRIVATE
    $<$<AND:$<CONFIG:Release>,$<CXX_COMPILER_ID:Clang,AppleClang,GNU>>:-O3;-ffast-math>)
target_link_libraries(modu PRIVATE Threads::Threads)
