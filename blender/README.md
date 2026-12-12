# 桃花源记 · 武陵春

[实时三维](https://jimliu.github.io/taohuayuan/)　[封面](../film/cover.jpg)　[镜头索引](notes/stills/storyboard.jpg)　[试片与修订](notes/iterations.md)

李立宏的朗读贯穿 4 分 08 秒。正文保留原有停顿，32 秒左右的器乐段留给出洞后的田野、倒骑吹笛和水边生灵。全片 62 个镜头，1920 × 1080，24 帧/秒，共 5952 帧。画面里的楷书已随朗读合成，复制 MP4 就可以看。MP4 内另存 40 句原文文本轨，默认关闭。若播放器自行打开原文轨造成两层文字，请把播放器的字幕设为关闭。

## 从片中找场景

| 时间 | 视点 |
| --- | --- |
| 00:00–00:40 | 沿溪行船，鱼跃、桃林、花蕊、芳草和水上落英 |
| 00:40–01:06 | 沿着水源找到洞口，舍船入山 |
| 01:06–01:24 | 田野展开，驮童的牛走过田埂。01:16 起接三镜倒骑横笛 |
| 01:24–01:47 | 石阶柳汀，池鱼入水，岸边泽蛙、竹林、鸟雀 |
| 01:47–01:52 | 鸡群争粟，两只公鸡扑翅。犬只留在后景 |
| 01:52–02:12 | 换到稻田中牵耙的耕牛，随后看种作、老幼和迎客 |
| 02:12–03:14 | 设酒、乡邻围席，灯下虫鸣，天明辞别 |
| 03:14–04:08 | 出洞、留记、郡府、重寻、南阳书斋与空溪 |

[逐镜帧表、镜头和光圈](notes/shots.md)　[原文时间表](lettering/reading.srt)　[书法动画](lettering/README.md)　[动作和拟音](notes/animals.md)

时间轴按 1 起算。第 N 帧开始时间为 (N − 1) / 24 秒。MP4 有 28 个可跳转章节。网页篇目另外将间奏分列，01:16 跳到倒骑牧童，01:39.520 跳到“土地平旷”的朗读起点。默认音轨为朗读、原配乐与环境声的 48 kHz 立体声混音，第二条音轨保留项目的 44.1 kHz AAC 原录音。两条都含朗读。原文采用“不复得路”，录音此处听作“无复得路”，保留原有声音和底本。

## 网页和本机导出

运行 `npm ci` 和 `npm run film` 后打开[版本总览](http://127.0.0.1:4178/)。点选画面即可进入三维场景，拖动环顾，滚轮推拉。旧版漫游、初稿分镜和四时小景归入[独立目录](../legacy/README.md)。

- 写实《武陵春》是默认画面。动画《绮春》有单独的人物、植被、建筑和[机位表](notes/shots-petal.md)。[墨渡、听雨](../cpp/README.md)保留在网页的风格切换中。本轮只输出写实字幕电影。
- 实时路径优先使用 WebGPU，可回退到 WebGL 2。Three.js 用于相机与空间计算。自动画质会随负载变化，可手动调整。离线版使用不同的光线追踪、景深与运动模糊，画面会有差异。
- 更改 `src/live` 后运行 `npm run build:live`。完整静态站使用 `npm ci`、`npm run build`、`npm run preview`。构建时两个场景清单生成 139 个二进制分块。站点不包含影片、影片链接或离线工程。

## 在 Blender 中编辑

使用 Blender 5.3.1 打开压缩工程，先读文本编辑器中的 **00 · 读我**。时间轴标记已绑定主摄影机。选中相机可更改位置、焦距和光圈。船沿 +Y 入溪，Z 轴向上，一单位为一米。竹林、房屋、花树和篱笆多用实例。只想改其中一个时，先复制为单用户。山外的郡府和南阳书斋各有独立场地。

视频序列编辑器的第 1 通道为原录音，第 2 通道为环境和动作声，两者可以单独静音。附带的竖屏机位仅供重新取景。直接按 F12 使用工程内的 Cycles 设置，3840 × 2160、64 采样。可先把分辨率百分比调到 25% 试镜。写实工程的图像编辑器包含“桃花源记 · 片头封面”。题图与书法在最终合成阶段加入。

本次 MP4 由 Blender 求值后的几何、骨架变形、形态键、相机和材质数据经独立 Apple Metal 光线追踪器输出。逐镜写入无损 RGB 4:4:4 缓存，统一叠加字幕后再编码为 H.264、BT.709、4:2:0。每像素 720 个样本分布在 30 个快门时刻。快门角按镜头调节。写实路径在采样分组可整除时，对每个像素同时追踪四条路径并按原顺序累积。Cycles 与 Metal 对水面、雾、灯光、材质节点、风动和快门的处理略有不同。

## 从源码重建

在仓库根执行。整片流程在 Apple Silicon 上使用 Blender 5.3.1、macOS 命令行开发工具、支持硬件光追的 Metal GPU、Python 3、Node.js、FFmpeg 和 ffprobe。FFmpeg 必须带 libx264 和 libx264rgb。为工程、纹理、动画、逐镜 RGB 和合并缓存预留足够空间。先选一个新的工作目录并记下路径。

```sh
export CACHE="$(mktemp -d)"
echo "$CACHE"
bash blender/render.sh
```

`$CACHE/release/` 中的 `taohuayuan.mp4` 和 `taohuayuan.blend` 是成片和带两路声音的工程。`$CACHE/main.blend` 为混音前的中间工程。核对后再将交付文件和 `poster.jpg` 放入 `film/`。同名 SRT 是核对稿，另存于剪辑目录可避免外部播放器自动加载。

默认的 `--overlap` 让 CPU 在 GPU 拍后续镜头时，先把写好的 RGB 片段与书法合成。同一条编码流持续到片尾，核对 RGB 全片摘要后才交给封装脚本。若无法复用预合成结果，封装脚本会从无损 RGB 重新合成。

渲染期间可另开终端，在项目根运行 `python3 blender/metal/progress.py /原工作目录`。它从日志读取已经拍到的帧、已写完的镜头和已交给 CPU 的帧数，不占用渲染 GPU。当前镜头有两次以上日志时，按该镜帧速估算其剩余时间。其余镜头按已计时的平均帧速估算。此处未计入最终封装和检查。渲染长镜头时日志通常每 12 帧更新一次。

中断后保留原目录，执行 `REUSE=1 CACHE=/原工作目录 bash blender/render.sh`。脚本检查几何、参数和渲染器的签名，并验证已写完的镜头，未写完的镜头从头拍。若更改模型、材质或镜头，使用新目录。仅检查构图时可在新目录指定 `SAMPLES=24 PHASES=1` 做低采样测试。

### 只改封面、字幕或声音

默认写实字幕版以 `film/cover.jpg` 为源，在原时间线的第 1 至 66 帧显示封面，随后用 27 帧淡入。第 97 帧起按原编码复制，音频和字幕没有统一偏移。若已有无声字幕缓存，可按[片头合成](lettering/README.md#片头合成)直接更新。

保留 `$CACHE/frames/main-rgb.mp4` 和 `$CACHE/mix/`。当画面、剪辑和时长完全不变时，可在新目录复用无损画面，跳过耗时的三维渲染。若改过字形或笔触，先按[字幕说明](lettering/README.md)重新制版。若改过声音，先换好对应的混音。下面的操作只生成一版带字成片，原来的文件仍可比较。

```sh
POST="$(mktemp -d)"
ln -s "$CACHE/frames/main-rgb.mp4" "$POST/main-rgb.mp4"
EDITIONS=subtitled bash blender/metal/finish.sh "$CACHE" "$POST" "$POST/release"
python3 blender/qa/check.py "$POST/release" --mix "$CACHE/mix" --ink
```

### 单独生成场景

单独生成可编辑的基础工程无需运行整片渲染。将 `--petal` 加在 `--output` 前可改建绮春场景。

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
"$BLENDER" -b --factory-startup --python-exit-code 1 -P blender/build.py -- --output "$CACHE/base.blend"
"$BLENDER" -b "$CACHE/base.blend" --python-exit-code 1 -P blender/verify.py
```

## 可选的工程与成片检查

```sh
python3 blender/qa/check.py "$CACHE/release" --cache "$CACHE" --mix "$CACHE/mix" \
  --shots blender/notes/shots.md --stems --ink
python3 blender/qa/frames.py "$CACHE/release/taohuayuan.mp4" \
  --rgb "$CACHE/frames/main-rgb.mp4" --board "$CACHE/board.jpg"
"$BLENDER" -b --factory-startup --python-exit-code 1 -P blender/qa/packed.py -- \
  "$CACHE/release/taohuayuan.blend" "$CACHE/mix/effects.flac"
```

第一项检查音轨、时基、章节、字幕、笔画反差、分镜与拟音。macOS 可先运行 `swiftc -O blender/qa/native.swift -o "$CACHE/native"`，再将环境变量 `AVCHECK` 设为该可执行文件的路径，第一项增加 `--native`。第二项解码全片和全部音轨，列出同镜中的亮度跳变，用无损缓存重新合成字幕，逐帧对照整幅画面和字幕区域的亮度、色度，再把各镜中帧排成索引。带封面的版本从第 97 帧起比较，另看开头的静帧和淡入。第三项从工程中独立提取已打包的声音和说明，逐项核对。

还可用带 NumPy 的 Python 运行 `python3 blender/qa/reading.py "$CACHE/release/taohuayuan.mp4" "$CACHE/mix/effects.flac"`。它以原录音为参照，在 40 个语句区间内分别向前、向后搜索 200 毫秒，检查混音和封装是否造成声音偏移。配音的读法、停顿与字幕之间的关系仍需试听判断。

## 材料与局限

[各项署名和使用范围](notes/credits.md)　[环境录音](foley/SOURCES.md)　[人脸素材](faces/SOURCES.md)　[场景与原录音](../assets-src/LICENSES.md)

桃源是文学空间。山川方位、村庄布局、人物长相均有创作。手指、布料、发丝和部分步态仍有数字建模痕迹，没有逐字对白口型或全身衣物碰撞。朗读和原配乐来自项目提供的素材，公开传播前请核实授权范围。
