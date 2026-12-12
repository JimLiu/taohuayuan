# 桃花源记 · 动画字幕

网页播放和离线合成共用 `film/ink.js`。字形取自本目录的马善政楷书，许可与署名见 `OFL.txt`，网页脚本也保留完整许可。只需要显示字幕时，直接加载已生成的脚本即可。字体无须安装，断网打开本地页面也可用。

## 网页

```html
<script src="./ink.js"></script>
<script>
  const audio = document.querySelector('#sound')
  const ink = window.WulingInk(document.querySelector('#ink'))
  // 每次绘制三维画面后调用，可用任意方向拖动后的实际秒数。
  ink.draw(audio.currentTime)
  // 关闭字幕时调用 ink.clear()
</script>
```

使用独立的透明 2D 画布，尺寸和位置对准影片有效画面，按设备像素比设置画布的物理宽高。播放器负责调用时机和控制栏避让。字幕会自行处理换句、停顿与画布尺寸变化。

## 离线合成

在项目根目录执行以下命令。需要 Node.js、FFmpeg、FFprobe。输入为本片的 1920×1080、24 fps、5952 帧、BT.709 无声视频。输出也是无声视频，可在最终封装时加入原有音轨。请给输出文件使用新名称。

```sh
bash blender/lettering/burn.sh silent.mp4 captioned.mp4
```

若要在现有编码流程中一次完成合成，用 `node blender/lettering/overlay.mjs` 输出 24 fps 的透明 RGBA 字幕区域。每帧 1280×288，直通 Alpha，左上角在原片的 (320, 792)。通过管道交给 FFmpeg 即可，滤镜与色彩设置见 `burn.sh`。

仅检查某个片段时，附加两个参数指定首帧和帧数。第一帧对应 0 秒。下例把第 795 帧起的一秒字幕区域存成透明影片。

```sh
node blender/lettering/overlay.mjs 795 24 | ffmpeg -nostdin -n \
  -f rawvideo -pixel_format rgba -video_size 1280x288 -framerate 24 -i pipe:0 \
  -c:v qtrle -pix_fmt argb -an sample.mov
```

## 重新制版

在装有 Swift 和 CoreText 的 macOS 上执行 `node blender/lettering/build.mjs`。制版程序核对 `blender/lettering/reading.srt` 的 40 条字幕与 `src/story/chapters.js` 的原文，将全部 320 个汉字依次匹配 `src/story/narration.js` 的时间。标点随分句入画，保留原文的“不复得路”。根据朗读中的停顿分成 47 次出字，个别字的暖金时长按录音收短，以免停顿时一直亮着。此过程只重建网页脚本，原字幕、逐字时间文件和配音保持不变。

`glyphs.swift` 从字体提取 214 个所需字形，`player.js` 负责排字、字影、笔触显现和随语音流动的暖色。屏幕与影片使用同一套像素计算。入场按笔画位置和句内顺序展开，播放期间文字位置固定。各字形、笔触纹理和亮度都由绝对时间确定，跳转、暂停和逐帧导出可复现。

## 片头合成

[片头封面](../../film/cover.jpg)为 3840 × 2160 的独立题图。用 `swift blender/lettering/cover.swift scene.png cover.jpg 3840` 可在 macOS 上重排一张 16∶9 的无字底图。文字使用马善政楷书、宋体和 Baskerville。

在已有无声字幕成片及无损 RGB 缓存时，只需重做头四秒。以仓库根为起点，`CACHE` 指向保留的工作目录。请给输出指定新目录。

```sh
POST="$(mktemp -d)"
python3 blender/lettering/opening.py "$CACHE/frames/taohuayuan-silent.mp4" \
  "$CACHE/frames/main-rgb.mp4" film/cover.jpg "$POST/titled.mp4"
ffmpeg -nostdin -n -i film/cover.jpg -vf 'scale=1920:1080:flags=lanczos' \
  -frames:v 1 -q:v 1 "$POST/poster.jpg"
node blender/soundtrack.mjs "$POST/titled.mp4" "$POST/taohuayuan.mp4" \
  "$POST/taohuayuan.srt" "$CACHE/mix/ambient.m4a" "$POST/poster.jpg"
```

`opening.py` 将 66 帧静置、27 帧淡出和原画衔接在同一条时间线上。保留最后三帧的原画与书法预显，4 秒处接入原 H.264 关键帧。后续 5856 帧直接复制。`soundtrack.mjs` 添加混音、原声、章节、文字轨和静态缩略图。默认的写实字幕流程会自动执行这两步。
