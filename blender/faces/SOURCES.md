# 人物头部与手部素材

这些素材取自 MakeHuman 官方发布的 [CC0 基础资产](https://github.com/makehumancommunity/makehuman/blob/master/LICENSE.md#c-the-license-for-the-bundled-assets) 与 [CC0 系统资产包](https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html)。原作署名包括 Manuel Bastioni、Data Collection AB、Joel Palmius、Jonas Hauquier 和 MakeHuman 团队。

* `portraits.npz` 保存了 [hm08](https://github.com/makehumancommunity/makehuman/blob/master/makehuman/data/3dobjs/base.obj) 的头颈截取、UV 坐标、眼部网格，以及叠加 [macrodetails](https://github.com/makehumancommunity/makehuman/tree/master/makehuman/data/targets/macrodetails) 下 asian-male-young、asian-female-young、asian-male-old、asian-male-child 形变后的头部顶点。高精度眼、眉、睫毛采用官方系统资产 high-poly、eyebrow001、eyelashes01 的权重拟合。
* JPG 为官方系统资产 young_asian_female、young_asian_male、middleage_asian_male、old_asian_male 的面部 UV 区域裁剪和压缩版。眼部 PNG 对应 brown_eye、eyebrow001 和 eyelashes01。
* `expressions.npz` 使用 Mika Suominen 创作的 [Faceunits 01](https://static.makehumancommunity.org/assets/assetpacks/faceunits01.html)。[官方发行包](https://files.makehumancommunity.org/functional/faceunits01.zip)中的 `packs/faceunits01.json` 逐项标注 CC0。选用 28 个眼、眉、颊、唇和下颌形变，按截取后的顶点顺序重新映射，再按眉、睫、眼球的拟合权重传递位移。保存为 Blender 局部坐标下以米计的顶点偏移量。
* `hands.npz` 使用同一 hm08 网格的单手、腕部、UV 坐标与指节定位，叠加 asian-male-young 形变。按每根手指的三个骨段分配权重，沿网格邻接边平滑权重，再分别调整拇指对掌、其余四指屈伸和指间间距。文件中存放放松、摊掌、握杆、虚拢、抱拳、持石和松手过渡七组局部坐标。`middleage_lightskinned_male_diffuse2.png` 为系统资产 middleage_asian_male 的原始底色贴图，渔人的掌指仅取用其中的手部 UV。

建模脚本 [cast.py](../cast.py) 在这些数据上制作发髻、胡须、斗笠、蓑衣和交领服饰，并为渔人和村老编排眼神、手势与对答。未引入 MakeHuman 程序代码，也未使用原网页版许可不明的渔人和老者网格。
