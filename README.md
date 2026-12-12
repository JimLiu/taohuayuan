# 桃花源记 · 桃源漫游

[进入桃源](https://jimliu.github.io/taohuayuan/)　·　[旧版目录](https://jimliu.github.io/taohuayuan/legacy/)　·　[制作记录](blender/notes/iterations.md)

![桃花源记，渔人乘舟进入桃林](film/cover.jpg)

陶渊明原作，李立宏朗读，宝玉制作。沿着武陵溪，从桃林、山隙到桑竹田园，再随渔人出山寻路。全篇 4 分 08 秒，书法字幕随朗读逐句显现。打开首页后任选画面，进入实时三维场景。

## 四种画面

| 入口 | 看点 |
| --- | --- |
| [武陵春 · 写实](https://jimliu.github.io/taohuayuan/film/3d.html?style=real) | 默认版本。62 个镜头，水上落英、倒骑吹笛、稻田春耕和灯下围席。 |
| [绮春 · 动画](https://jimliu.github.io/taohuayuan/film/3d.html?style=petal) | 另建人物、屋舍和花树，以圆润造型、明亮春色讲同一段故事。 |
| [墨渡 · 水墨](https://jimliu.github.io/taohuayuan/film/3d.html?style=ink) | 以 C++ 和 WebAssembly 处理墨色、纸地和青绿山层。 |
| [听雨 · 雨景](https://jimliu.github.io/taohuayuan/film/3d.html?style=rain) | 宽幅雨景、湿石反光与灯火，另有一条雨天混音。 |

进入场景时先停在桃林。点 **从头朗读** 从开头听，点 **篇目** 按原文跳转。切换风格会保留朗读进度。拖动环顾，滚轮或双指缩放，双击回正。空格控制暂停，左右键跳五秒，C 切换字幕，M 切换静音，H 隐藏控件。

浏览器优先使用 WebGPU，也支持 WebGL 2。首次进入需下载对应的模型、贴图、动作与声音。场景数据约 108 MiB，动画版约 65 MiB。写实、水墨、听雨共用场景，切换时可复用缓存。设备负载较高时可在 **画质** 中选择 **流畅**。

## 旧版目录

- [豁然开朗](https://jimliu.github.io/taohuayuan/legacy/v1/) 保留早期 Three.js 漫游的 28 幕、自由行走、原文和白话对照。[操作方法](legacy/README.md)
- [武陵春初稿](https://jimliu.github.io/taohuayuan/legacy/first/) 按原剪辑次序收录 42 幅分镜，可放大、翻页或在手机上横划。
- [柳汀四时](https://jimliu.github.io/taohuayuan/legacy/seasons/) 切换春夏秋冬四幅水亭小景，可单独开启环境声。

## 本机与发布

建议使用 Node.js 24。首次运行请在仓库根目录安装依赖。

```sh
npm ci
npm run film
```

打开[本机预览](http://127.0.0.1:4178/)。如需修改页面，可用 `npm run dev` 在 5178 端口开发。更改 `src/live` 后执行 `npm run build:live` 更新运行脚本。

`npm run build` 生成 `dist/`。推送到 `main` 时，[GitHub Actions](.github/workflows/pages.yml) 只把该目录发布到 GitHub Pages。构建过程按清单拷贝浏览器资源，将三维模型转为带校验值的二进制分块，并检查发布目录内有无视频文件或链接。网页无需预渲染影片。离线导出和打包后的大型 Blender 工程留在本机。

## 建模与声音

- [Blender 工程重建与本机导出](blender/README.md)　[写实分镜](blender/notes/stills/storyboard.jpg)　[62 镜参数](blender/notes/shots.md)
- [C++ 水墨与雨景](cpp/README.md)　[书法字幕](blender/lettering/README.md)　[40 句原文时间表](blender/lettering/reading.srt)
- [画面、字体和录音来源](blender/notes/credits.md)　[旧版素材清单](assets-src/LICENSES.md)

桃源的地形、人物与聚落依原文创作。朗读与原配乐沿用项目提供的录音，仓库未附独立发行授权凭证。再利用时请核实相应权利。
