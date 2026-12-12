# 墨渡与听雨

打开[实时 3D](https://jimliu.github.io/taohuayuan/film/3d.html?style=ink)，选择“水墨 C++”或“听雨”。本轮保留两种可交互风格，单独交付的 1080p 字幕电影采用写实篇。

两种风格与写实篇共享 62 个镜头、5952 帧、人物姿态、风动和动作时间。水墨篇用淡色纸地、青绿山层和少量桃红组织画面。听雨篇用 2∶1 画门、冷色散射与屋中暖光构成反差。第 4924 帧放下的小石，在第 5162 帧的寻路镜头中再现。保留了春耕、倒骑吹笛和鸡群的独立动作。

## 两条路径

- 原生 `src/movie.cpp` 使用 C++17、CPU 光栅化、景物动作与形态插值、阴影、反射和墨色合成。`src/scene.hpp` 读取共享几何与动作，`src/raster.hpp` 负责投影、遮挡与光栅化，`src/wash.hpp` 控制水墨画面。可在无浏览器的环境下单独检查水墨镜头。
- 网页端将 `web/studio.cpp` 编译为 WebAssembly。它引用 `src/brush.hpp` 和 `src/rain.hpp`，给画面提供着色参数与机位变化。WebGPU 或 WebGL 2 负责实际绘制。另有离线的 `../blender/metal/rain.metal`。改变笔触、雨天或相机逻辑后应重新构建 WASM 与网页。

## 从仓库根目录检查

本地网页包已包含离线使用的 WASM。重编译时需要支持 wasm32 的 Clang 和 wasm-ld，或可运行 `zig wasm-ld` 的 Zig。可用 `WASM_CXX`、`ZIG` 指明程序路径。

```sh
python3 cpp/tools/wasm.py
npm run build:live
npm run film
```

将场景解压到新的临时目录，不执行场景脚本。解包工具按分块内容校验摘要。C++ 和网页各自对镜头首尾、牛蹄、手、拟态生物和面部取样，对照模型矩阵、形态、法线。

```sh
BASE="$(mktemp -d)"
python3 cpp/tools/unpack.py "$BASE/world"
clang++ -std=c++17 -O3 cpp/tools/check.cpp -o "$BASE/check-pose"
node cpp/tools/check.mjs "$BASE/check-pose" "$BASE/world" \
  1 203 719 1534 1825 1903 1989 2121 2574 2641 2655 2718 3073 3258 3945 4018 4091 4303 4737 5793 5952
```

也可以运行 `cmake -S cpp -B "$BASE/build" -DCMAKE_BUILD_TYPE=Release` 和 `cmake --build "$BASE/build"` 编译 `modu`、`check-pose`。检查单个水墨镜头时，在同一个终端使用 `python3 cpp/tools/render.py "$BASE/world" "$BASE/test" --shots 18 --width 640 --aa 1`。输出为无声的镜头缓存。完整离线导出还要单独加声音和字幕。

## 美术参照

参考 [cpp-3d-styles](https://github.com/petergpt/cpp-3d-styles) 的 [473 号水墨方案](https://github.com/petergpt/cpp-3d-styles/blob/main/skills/code-to-video-cpp/library/recipes/473.json)，将墨色浓淡和空间层次用于桃源自己的模型。雨光篇的参照是用户提供的《離海十二步》，结合项目的 [V3 摄影说明](https://github.com/petergpt/cpp-3d-styles/blob/main/skills/code-to-video-cpp/references/photography.md#L16)与[导演笔记](https://github.com/petergpt/cpp-3d-styles/blob/main/skills/code-to-video-cpp/references/direction.md#L11)研究雨天色温、景深和前后呼应。没有证据能将该片唯一对应到某一编号模板。[503 号湿路](https://github.com/petergpt/cpp-3d-styles/blob/main/skills/code-to-video-cpp/library/recipes/503.json)只作材料参照。三维资产、角色和行舟路线仍用《桃花源记》场景。
