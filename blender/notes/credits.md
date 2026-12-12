# 《桃花源记》美术与声音来源

核对日期为 2026 年 12 月 12 日。范围包括本项目的 Blender 建模与配音脚本、影片和实时网页。下列署名便于片尾制作和复查来源。**本页不代表整片、原声或工程已取得发行许可。**

## 发行前先核对原声

**原作**　东晋陶渊明《桃花源记》。项目按原文分章，以朗读定时，见[电影字幕](../lettering/reading.srt)和[章节表](../../film/chapters.js)。[古文对读本](https://zh.wikisource.org/zh-hans/桃花源記)可供校读。现代录音、配乐和整理本的权利需分别核实。

**朗读**　李立宏，按项目原署名。依[原素材清单](../../assets-src/LICENSES.md)，项目方提供的朗读经修剪、转码，工作文件为 `assets-src/web/audio/taohuayuan-lilihong.mp3`，影片使用 `src/assets/audio/taohuayuan-lilihong.m4a`。录音保留片头、间奏和片尾音乐。未在核查范围内找到原始节目或唱片出处、录音制作方、配乐曲名、词曲及演奏署名或授权凭证，无法据此确认上述信息和使用权。

请向提供方核实原始版本及各方权利，分别查验朗读表演、录音、音乐作品和所用音乐录音的许可范围。核查时应考虑剪辑混音、与画面同步、平台传播、公开放映、商业使用和可提取素材的工程交付，并按凭证确认署名、平台、地区和期限。若范围未确认，可重新录制朗读并使用许可明确的配乐，或仅保留独立环境声。

| 交付物 | 应检查的位置 |
|---|---|
| 1080p 字幕成片 | [封装脚本](../soundtrack.mjs)将自然声与朗读混音作为默认音轨，另外保留一条原录音。主片的两条音轨都包含项目提供的朗读与音乐，替换时须逐条检查。 |
| 实时网页 | `film/runtime/` 中的 `reading.m4a`、`petal.m4a`、`rain.m4a` 均含原声成分。从第 16、82、177 秒起分别抽查 3 秒，解码后的波形与原声同段高度相关。网页静音仍会保留音频文件。 |
| 可编辑工程 | [主片打包脚本](../finish.py)把原录音内嵌在序列编辑器第 1 通道。[音效打包脚本](../attach.py)可在第 2 通道加独立音效。若移除朗读，需检查声音数据块和打包资源，另存副本后重新打开核对。 |
| 竖屏短片与《柳汀四时》 | [《鸡犬相闻》和《溪春》的混音脚本](../foley/mix.mjs)只为这两段混入环境和动作声。[《柳汀四时》声景](../seasons/sound.md)独立制作。按这些脚本制作时均未加入主片朗读或其配乐。交付时以实际封装的音轨为准。 |

### 单独保留旧版漫游

[旧素材记录](../../assets-src/LICENSES.md)中，参考页面的渔人、扫地者和女子缺少许可信息。此次发布的[旧版漫游](../../legacy/v1/index.html)将渔人和扫地者替换为代码构建的人物。发行包只引用参考网格中的岩石和蕨类，未使用三个旧角色。旧的本地内联副本、缓存和原始建模素材均不随 Pages 发布。

写实和动画的 Blender 人物与[三维导出](../web/pack.py)使用独立的建模流程。旧清单中的 Quaternius Stylized Nature MegaKit 仅作参考，未列为本片使用素材。

## 画面与字体

- **人物**　MakeHuman 团队，含 Manuel Bastioni、Data Collection AB、Joel Palmius、Jonas Hauquier。写实人物头颈、手腕及手指取自 hm08 基础网格，使用拟合的体型、眼眉睫毛及皮肤纹理。见[官方随附资产许可第 C 节](https://github.com/makehumancommunity/makehuman/blob/master/LICENSE.md#c-the-license-for-the-bundled-assets)及[系统资产清单](https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html)，对应项目标注 CC0。绮春版重做了[圆润脸型和表情](../petal_cast.py)，[牧童按笛](../herdboy.py)等动作仍使用拟合手部。
- **表情形变**　Mika Suominen 的 [Faceunits 01](https://static.makehumancommunity.org/assets/assetpacks/faceunits01.html)。官方网页列作者和下载入口。[本地人物来源记录](../faces/SOURCES.md)记载发行包内 `packs/faceunits01.json` 逐项注明 CC0，并说明 28 组形变的重映射。此次未重新核验压缩包内的逐项声明，建议随原始资产留存该清单。
- **字幕书法**　[Ma Shan Zheng](https://github.com/googlefonts/mashanzheng)（马善政楷书），Copyright 2018 The Ma Shan Zheng Project Authors。[字形脚本](../lettering/glyphs.swift)从字体生成字幕用灰度字图。[网页字幕](../../film/ink.js)保留了[随字体附带的版权与许可全文](../lettering/OFL.txt)。再分发字体软件时请保留声明和 [SIL Open Font License 1.1](https://openfontlicense.org/open-font-license-official-text/)，并遵守其单售、修改及命名等条款。字体许可不要求使用它制作的影片采用同一许可。
- **场景与动作**　村舍、器物、渔舟、桃树、禽兽、牛背牧童及水榭由项目脚本建模与编排。造型文献分别见[屋舍与器物](hamlet.md)、[人物与舟](cast.md)、[桃林与白鹭](orchard.md)、[桃枝与山雀](boughs.md)和[鸡犬与溪鱼](animals.md)。参考图、影片与文献用于研究构图和形制，若宣传或附录直接使用原图、原片段，还应核对其单独许可。

### Poly Haven 模型与材质

以下为建模脚本实际引用的 8 项模型和 14 项纹理。已核对各条作者和 CC0 标记。[Poly Haven 资产许可](https://polyhaven.com/license)适用于其发布的模型与贴图。各版取用、裁切、调色和简化程度不同，原始目录及蕨类透明通道合成见[素材清单](../../assets-src/LICENSES.md)。

| 使用处 | 原始素材与作者 |
|---|---|
| 溪岸、石滩、洞道 | [Rock Moss Set 01](https://polyhaven.com/a/rock_moss_set_01)、[02](https://polyhaven.com/a/rock_moss_set_02) 由 Kless Gyzen 制作。[Rock 07](https://polyhaven.com/a/rock_07) 由 Jenelle van Heerden 制作。[Stone 01](https://polyhaven.com/a/stone_01) 由 Dario Barresi、Rico Cilliers 制作。 |
| 林下蕨草、灌木、根系及倒木 | [Fern 02](https://polyhaven.com/a/fern_02) 由 Rico Cilliers、Rob Tuytel 制作。[Shrub 03](https://polyhaven.com/a/shrub_03) 由 Rico Cilliers 制作。[Root Cluster 01](https://polyhaven.com/a/root_cluster_01) 由 Jenelle van Heerden、Rico Cilliers 制作。[Dead Tree Trunk](https://polyhaven.com/a/dead_tree_trunk) 由 Rob Tuytel 制作。 |
| 砾石、泥地、林地和田埂 | [Ganges River Pebbles](https://polyhaven.com/a/ganges_river_pebbles)、[Dry River Pebbles](https://polyhaven.com/a/dry_river_pebbles) 由 Amal Kumar 制作。[Forest Ground 04](https://polyhaven.com/a/forest_ground_04) 由 Rico Cilliers、Rob Tuytel 制作。[Forest Leaves 02](https://polyhaven.com/a/forest_leaves_02)、[Brown Mud Leaves 01](https://polyhaven.com/a/brown_mud_leaves_01)、[Grass Path 2](https://polyhaven.com/a/grass_path_2) 由 Rob Tuytel 制作。 |
| 峭壁、井石、浅滩和石阶 | [Cliff Side](https://polyhaven.com/a/cliff_side) 由 Dario Barresi、James Ray Cock、Jenelle van Heerden 制作。[Lichen Rock](https://polyhaven.com/a/lichen_rock) 由 Rico Cilliers 制作。[Mossy Rock](https://polyhaven.com/a/mossy_rock) 由 Rob Tuytel 制作。 |
| 树皮、茅顶、船板、木构件 | [Pine Bark](https://polyhaven.com/a/pine_bark) 由 Dimitrios Savva 制作。[Chinese Hackberry Bark](https://polyhaven.com/a/chinese_hackberry_bark) 由 Charlotte Baglioni 制作。[Reed Roof 04](https://polyhaven.com/a/reed_roof_04)、[Brown Planks 09](https://polyhaven.com/a/brown_planks_09) 由 Rob Tuytel 制作。[Weathered Planks](https://polyhaven.com/a/weathered_planks) 由 Dario Barresi、Dimitrios Savva 制作。 |

## 环境录音与合成

逐一核对了以下 17 条 Freesound 原录音页面的 Creative Commons 0 标记。23 个本地摘录的 FLAC 作者、来源链接、许可字段与[音源表](../foley/SOURCES.md)相符。摘录来自高码率 Ogg 试听文件，经过剪辑、滤波、淡化和电平调整。原始区间、声道和文件名见音源表。

| 场景 | 原录音作者及链接 |
|---|---|
| 鸡鸣、啄食、振翅、犬吠 | [nickcase](https://freesound.org/people/nickcase/sounds/553067/)、[evsecrets](https://freesound.org/people/evsecrets/sounds/346961/)、[fthgurdy](https://freesound.org/people/fthgurdy/sounds/536693/)，犬吠由 Sadiquecat 提供[第一声](https://freesound.org/people/Sadiquecat/sounds/850822/)和[第二声](https://freesound.org/people/Sadiquecat/sounds/850823/)。 |
| 村落、林鸟、风吹枝叶 | [lastraindrop](https://freesound.org/people/lastraindrop/sounds/799651/)、[Nordliecht](https://freesound.org/people/Nordliecht/sounds/855957/)、[Anya_Media](https://freesound.org/people/Anya_Media/sounds/523389/) |
| 蛙声、夜虫、促织 | [Kamix0](https://freesound.org/people/Kamix0/sounds/391520/)、[Lenguaverde](https://freesound.org/people/Lenguaverde/sounds/717766/)、[Ashe Kirk（OwlStorm）](https://freesound.org/people/OwlStorm/sounds/320145/)、[TRP](https://freesound.org/people/TRP/sounds/573827/) |
| 溪水、船边拍水、落篙 | [gluckose](https://freesound.org/people/gluckose/sounds/333987/)、[AugustSandberg](https://freesound.org/people/AugustSandberg/sounds/509323/)、[Fenodyrie](https://freesound.org/people/Fenodyrie/sounds/588307/) |
| 鱼跃、归水、蛙入水、水泡 | [kylecutsfilms](https://freesound.org/people/kylecutsfilms/sounds/443380/)、[paulprit](https://freesound.org/people/paulprit/sounds/507091/) |

**项目内合成**　[蹄音](../foley/steps.mjs)以两次短促接触和泥土的低频衰减表现承重，按落蹄时刻与草茎声混在一起。[牧童短笛](../foley/reed.py)以程序生成两句笛音与换气，输出 `reed.flac`，单列于上述实录之外。[听雨版](../foley/rain.py)合成雨幕、落滴、屋面和室内反射，叠加原有音效及朗读。[柳汀四时](../seasons/sound.py)将已有的水声、田野、鸟虫和枝叶片段与合成的风雪、气泡和振翅气流混合。

[CC0 1.0 说明](https://creativecommons.org/publicdomain/zero/1.0/)不要求署名，以上保留作者姓名或发布账号以便致谢和追溯。CC0 不提供权属担保，也不涵盖他人的隐私、肖像或商标等权利。各项许可仅对应相应素材，项目脚本、制作成果和整片并未因此一并转为 CC0。
