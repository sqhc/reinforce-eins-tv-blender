# v7 局部口腔与渲染验收

基线为 `2f30816`。Blender 5.2.2，DSH Blender 3.0.6。先构建头部口腔并验证，再处理材质阈值，重复场景检查、导出、重导入和动作复扫。[阶段一回执](phase1/)和最终版回执分开保留。

[中性主视觉](../../render/v7/neutral.png) · [Open](../../render/v7/open.png) · [腔体特写](../../render/v7/open_detail.png) · [半闭眼](../../render/v7/blink_half.png) · [局部慢转](../../render/v7/detail.mp4)

## 口腔和形变

只编辑 GEO-Head 的口周。将原先 18 个面所在的区域接到 8 圈各 40 个顶点的过渡面、唇缘、内壁和封底，复用原有材质。无新对象、牙齿或舌头。头部从 912 顶点、1,820 三角面变为 1,223 顶点、2,442 三角面。其余 174 个网格的坐标、连面和原有顶点组权重通过摘要比对。

原 GEO-Mouth 的 Basis、smile、open 坐标和全部形态键驱动保持不变。头部口周三个局部位移修改器读取嘴线的 open、smile 值，在骨骼蒙皮前抬起上唇、下移下唇或提起嘴角。新增顶点仅由原有 head 和 jaw 骨骼蒙皮。原下颌曲线仍可独立播放。

| 量测项 | 中性 | 微笑 | Open 强度 1 |
|---|---:|---:|---:|
| 原嘴线最大位移 | 0 | 2.60 mm | 3.40 mm |
| 头部新增区域最大位移 | 0 | 2.60 mm | 3.80 mm |
| 上下唇缘中央间距 | 1.96 mm | 1.96 mm | 9.16 mm |
| 正面中央可见开口 | 0 | 0 | 6.75 mm |
| 唇缘中点至封底沿 Y 的深度 | 20.00 mm | 20.00 mm | 20.00 mm |
| 看见内壁的射线，−30° / 正面 / +30° | 0 / 0 / 0 | 0 / 0 / 0 | 1,487 / 1,489 / 1,487 |

[测量数据](scene.json)使用 Idle 第 1 帧。每个视角在口部采样 161 × 63 条平行射线，参考平面间距 0.25 mm，检查头部首个命中三角形是否位于内壁，以及嘴线是否更靠前。中性时嘴线遮合唇缝，上下唇未焊接，保持有限间距以免下颌反向旋转导致重合。口袋向内封底，头部网格无开放边。侧视初测发现嘴角漏出内壁，收窄入口后复测为零。

![张口细节](../../render/v7/open_detail.png)

## 验收

| 项目 | v6.2 | v7 |
|---|---|---|
| 网格 / 顶点 / 三角面 | 175 / 33,760 / 66,916 | 175 / 34,071 / 67,538 |
| 骨骼 / Action / morph 对象 | 89 / 5 / 7 | 89 / 5 / 7 |
| audit_scene 含自交 | pass，异常 0 | pass，异常 0 |
| asm_scan | pass，2,028 对 | pass，2,028 对 |
| clash / float / contained / unresolved | 全 0 | 全 0 |
| strict asm_gate | pass，export_allowed=true | pass，export_allowed=true |
| GLB 与 FBX 各自重导入 | 89 / 5 / 7 | 89 / 5 / 7 |

- [基础审计](../audit_scene.txt)、[扫描](../asm_scan.txt)、[严格门禁](../asm_gate.txt)沿用原规则和允许范围。
- [形变后检查](expressions.json)逐一检查 Neutral、Blink、Squint、Wide、Smile、Open、Joy、Surprise 和 Blink 0.5。每档 175 个网格、67,538 个三角形。边界、非流形、退化、孤立点和边、自交、反向法线、零面积三角形均为 0。半闭眼保留原睫毛显隐。
- FaceDemo、FaceDemoV5 叠加中性、微笑、Open、Surprise 共检查 360 个头部状态。初版嘴角在下颌大角度旋转时自交，修正新增过渡圈权重后全部清零。
- 衣物沿用原 40 对测试，后发沿用每帧 560 对测试。五段动作的 289 个整数帧在源工程、[GLB](glb.json)、[FBX](fbx.json)分别复扫，指定相交均为 0。[后发回执](hair.json)和 scene.json 不覆盖任意动作混合或子帧。
- [烘焙](bake.json)保留共用姿态和 289 帧动作。原有动作的形态键均为中性，已逐帧确认唇缘驱动位移为零。导出保留口腔网格、下颌蒙皮和原嘴线形态键。外部引擎手动调 open 时，Blender 的位移修改器不会随模型运行。保持动作原有 jaw 角度并在蒙皮前补偿唇缘位移，才能复现相同开合。睫毛显隐规则仍为 blink ≥ 0.45 时隐藏同侧独立上睫毛。

## 外部驱动与动态复核

- [外部引擎驱动规范和示例](engine_drive.md)附 [266 个位置的补偿表](lip_profile.csv)。GLB 和 FBX 的半开与全开中央可见开口均为 3.00 和 6.75 mm。
- [牙列和舌头评估](teeth_tongue_assessment.md)采用射线试算，中档遮挡约 21%，没有新增几何。
- [289 帧动态回归](dynamic.md)覆盖衣物、后发、口周和其余网格。仅修正 FaceDemoV5 下颌 X 旋转曲线在 24–29 帧之间的反向旋转，原 4 帧嘴线接触已清零。无舌骨定位，另列下颌和颈骨距离。
- [Godot 4.5.1 实测工程](../../engine_test/README.md)已在 Metal 上运行，原始与最终 GLB 的补偿结果相同。Godot 4.6.3 用 Vulkan 正常复测，两档误差为 0 mm。Unity 编辑器许可不可用，[FBX 测试工程与降级模拟](../../engine_test/unity/README.md)分开记录。
- [引擎侧三阶重建](engine_style.md)附 [Blender / Godot 对照图](../../engine_test/open_comparison.png)。
- [姿态变量独立性](pose_independence.md)确认嘴部与服装、后发独立。清除六个共用位移会破坏 289 帧的避让。

## 渲染收尾

[Neutral 正面近景](../../render/v7/neutral_close.png) · [Open 正面近景](../../render/v7/open_close.png) · [30 帧渲染对照](render_regression.json)。修正后按相同路径重新渲染，30 帧解码 RGB 与基线对应帧全部相同，没有新增色阶爬动或描边断线。转台使用中性姿态，FaceDemoV5 的动态相交单独按网格检查。


| 设置 | v6.2 | v7 |
|---|---|---|
| View Transform / 渲染器 | Standard / EEVEE | 相同 |
| 分阶 | 23 个 Constant 三色标 | 相同 |
| 亮度阈值 | 0.36、0.72 | 相同 |
| 分界过渡总宽度 | 0，等效硬切 | 0.02，每侧 0.01 |
| 皮肤及眨眼盖阴影线性 RGB | (0.74, 0.66, 0.88) | 相同 |
| 其余 21 个阴影线性 RGB | (0.34, 0.36, 0.48) | 相同 |
| 主灯 / 采样 / Filter Size | 单一 Sun / 64 / 2.00 px | 相同 |
| 头、发、外套、短裙、翼的描边厚度绝对值 | 2.4、2.2、3.2、2.8、2.5 mm | 相同 |

此版本的 Shader to RGB 与 ColorRamp 无原生 softness 参数。材质中的 TV Edge 节点组通过 Softness 控制两处亮度阈值的局部混合。距阈值小于 0.01 时，按距离的二次函数将原阶色向相邻色的平均值混合，阈值之外保留原输出。阈值和平均色取自当前色标。将来重新设计色标时需同步更新节点组的 Edge 和 Mid 输入。

[103 个对象的轮廓及阴影检查](style.json)未发现开放边、标记硬边、平面着色面、标记接缝或 UV 坐标分裂边。检查四向图和局部慢转，未见接缝导致的断线或双线。斜角下颌附近会同时看见发帽边缘和脸部轮廓，属于不同表面的遮挡。保留原 outline-group、刘海短线和渲染专用反向外壳，不引入 Grease Pencil。

[30 帧局部对照](../../render/v7/rotation.png)采用 −14.5° 到 +14.5°、每帧 1° 的同路径相机。未见明显色阶爬动或主轮廓断裂。[相邻帧亮度差统计](rotation.json)包含相机运动和遮挡，只作辅助比较，不能单独归因于闪烁。

## 复现

从 Model_test 运行 `sh work/build_v7.sh verify` 复验交付工程。运行 `sh work/build_v7.sh build` 从基线重建两阶段工程、回执、导出与图像。完整构建会覆盖当前交付文件，依赖 Blender、仓库原 DSH 插件、ffmpeg 与 Pillow。手动清空姿态后的恢复方式沿用 [v6.2](../v62/README.md)。


### 复算本轮真实引擎与图像验证

在仓库根目录运行 `sh work/retest_v7.sh`。需要 Git 历史中的 1311119、Blender 5.2.2、ffmpeg 和带图形设备的 Godot 4.5.1。可用 BLENDER 与 GODOT 环境变量指定程序路径。脚本读取交付工程、更新回执和近景，不改写模型。切换 GPU 或渲染器后应重新比较同机前后帧。不同机器不要求 RGB 摘要一致。
