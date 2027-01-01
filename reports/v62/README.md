# v6.2 衣摆、睫毛和后发回归

基线为 GitHub main 的 `5de6078`。Blender 5.2.2，DSH Blender 3.0.6。未修改口腔、基础顶点坐标、拓扑、骨骼层级、形态键坐标或原表情驱动。没有新增对象、骨骼、动作、动作通道或形态键。

[半闭眼原图](../../render/v62/half_0.png) · [±30° 对照](../../render/v62/eyes.png) · [衣物检查图](../../render/v62/garments.png) · [30 帧检查图](../../render/v62/rotation.png) · [局部慢转](../../render/v62/detail.mp4)

## A 衣物层间检查

统计每个对象对发生至少一次三角形相交的整数帧数。[v6.1 原始逐帧记录](../v61/after.json)与[本版场景复扫](scene.json)使用同一组世界坐标 BVH 测试。检查五件衣物之间 10 对、五件衣物对双腿、袜和鞋主体 30 对，不使用装配豁免。另检查五件衣物各自的非共点三角形自交。

| 对象对 | v6.1 | v6.2 |
|---|---:|---:|
| Coat_Back_R / Coat_Side_R | 11 | 0 |
| Coat_Back_L / Coat_Side_L | 19 | 0 |
| Dress_Skirt / Coat_Side_L | 289 | 0 |
| Dress_Skirt / Coat_Side_R | 289 | 0 |
| Dress_Skirt / Coat_Back_L | 274 | 0 |
| Dress_Skirt / Coat_Back_R | 279 | 0 |
| Coat_Side_R / Leg_R | 0 | 0 |
| Coat_Side_R / Stocking_Long_R | 0 | 0 |

| 动作及该步复扫 | 检查帧 | 修改已有 coat_side_R_01 的局部位移 XYZ | 其他服装曲线 |
|---|---|---|---|
| [Idle](clothes_Idle.json) | 1–72 | 1、72 | 无 |
| [WingFlap](clothes_WingFlap.json) | 1–31 | 1、31 | 无 |
| [FaceDemo](clothes_FaceDemo.json) | 1–48 | 1、48 | 无 |
| [FaceDemoV5](clothes_FaceDemoV5.json) | 1–42 | 1、42 | 无 |
| [SecondaryFlow](clothes_SecondaryFlow.json) | 1–96 | 逐帧 | coat_back_L_01 和 coat_back_R_01 已有 X 旋转逐帧加 4.5° |

五段动作在原右侧摆位移上沿角色右侧再加 150 mm。原有提前展开的时间和幅度差保留。左侧摆第一节向左偏 165 mm，两侧第二节各向内补偿 140 mm，两侧后摆第一节向后偏 28 mm。这五项为未打键的共用姿态位移，按静置矩阵逆旋转变换到各自骨骼局部坐标。数值是骨骼位移，实际衣片位移由原权重混合。第一版试算曾向内收裙，画面出现髋部露肤，已弃用。最终短裙骨和短裙网格均未修改。外套轮廓比原版更向两侧展开。

## B 半闭眼

![正面和两侧半闭眼](../../render/v62/eyes.png)

两侧独立上睫毛的 hide_render 与 hide_viewport 读取同侧原 blink 值。从 0.45 开始隐藏独立上睫毛，眨眼盖上的线继续显示。降到阈值以下恢复。原对象、几何、贴图和 blink 驱动不变。这是离散显隐，未实现连续眼睑。0.5 正面与 ±30° 检查未见双线。

[八种预设和额外半闭眼审计](expressions.json)使用 DSH 原网格检查函数及默认阈值，传入依赖图求值后的对象。各档均包括 175 个网格、66,916 个三角形，边界、非流形、退化、孤点、孤边、自交和反向法线计数均为 0。额外逐三角形检查面积 ≤ 1e−14 平方米的数量，含完全闭眼在内均为 0。

Blender 中的可见性驱动随 blink 生效。导出前逐帧确认五段原动画的表情为中性、两条独立睫毛可见，固化该状态后移除内存副本的驱动。外部引擎自行控制 blink 时需同步隐藏相应独立上睫毛。

## C 后发动态

七束后发逐帧对照四片外套、双侧 Dress_Shoulder、全部 74 个 Wing 网格，含翼底与羽片。每帧检测 560 对，任何一对相交即计该组一帧。

| 动作 | 外套 v6.1 → v6.2 | 肩部 | 翼 |
|---|---:|---:|---:|
| Idle | 72 → 0 | 0 → 0 | 72 → 0 |
| WingFlap | 31 → 0 | 0 → 0 | 31 → 0 |
| FaceDemo | 48 → 0 | 0 → 0 | 48 → 0 |
| FaceDemoV5 | 42 → 0 | 0 → 0 | 42 → 0 |
| SecondaryFlow | 96 → 0 | 0 → 0 | 96 → 0 |

[原 v6.1](hair_v61.json) · [改衣摆后、改发束前](hair_pre.json) · [改后](hair_post.json)。仅衣摆调整后，SecondaryFlow 的后发与外套已降至 91 帧。以原提交为基线统计。

七束顶端第一圈发根固定。调整第 2–4 圈的 head 与 hair_back_01 权重，外侧两束的 hair_back_01 为 0.72、0.98、1，其余为 0.45、0.90、1，head 取互补值。hair_back_01 以未打键姿态向后偏 130 mm，发束更靠翼后。仅调整已有的 hair_back_01 旋转通道，WingFlap 1–31 的 X 加 1.5°、Y 加 5°，SecondaryFlow 1–96 的 X 加 5°。不改变其余后发骨的原摆动。

## 姿态、烘焙和验收

**在源工程中保留六个未打键位移。** 两段面部动作没有左摆、后摆和后发的动画曲线，因此使用已有骨骼的共用姿态。运行检查时读回文件保存的位移，清除上一个动作的影响，再恢复这些未打键值。手动清空全部姿态会丢失这些位移，重新引入相交，详见 scene.json 的 cleared_pose。可在 Blender 文本编辑器打开并运行 [restore_pose_v62.py](../../work/restore_pose_v62.py)，仅恢复这六个位置，不写关键帧。已测试清空后恢复。老版 reset 脚本会清空姿态，不适用于本版复扫。

| 验收 | v6.1 | v6.2 |
|---|---|---|
| 网格 / 顶点 / 三角面 | 175 / 33,760 / 66,916 | 相同 |
| audit_scene 含自交 | pass，异常全 0 | pass，异常全 0 |
| asm_scan | pass，2,028 对 | pass，2,028 对 |
| clash / contained / float / unresolved | 全 0 | 全 0 |
| asm_gate 严格检查 | pass，export_allowed=true | 相同 |
| GLB、FBX 各自重导入 | 89 骨 / 5 Action / 7 morph | 相同 |

[原审计](../audit_scene.txt) · [装配](../asm_scan.txt) · [门禁](../asm_gate.txt) · [动作烘焙](bake.json) · [GLB 回读](glb.json) · [FBX 回读](fbx.json)

289 帧骨矩阵最大烘焙误差 9.54e−7。GLB 和 FBX 在两个空场景中分别导入，父子关系和形态键名称通过比对。两种格式都保留 175 网格、66,916 个三角形。各自按导入后的动作逐帧复扫，衣物及后发检测均为零相交帧，不依赖重新加载源工程的共用姿态。这里仅检查列出的对象对及整数帧，未检验任意动作混合、子帧、完全包含或所有身体部位。

## 渲染回归

保持 Standard、23 个 Constant 三色标、单 Sun、64 采样和 2.00 px Filter。未修改 outline-group。下表为 Solidify 外扩厚度绝对值，负号代表反向外壳。描边仅在最终渲染生成，未应用到导出网格。

| 头 | 发 | 外套 | 短裙 | 翼 |
|---:|---:|---:|---:|---:|
| 0.0024 m | 0.0022 m | 0.0032 m | 0.0028 m | 0.0025 m |

局部慢转从 −14.5° 到 +14.5°，每帧 1°。逐帧观察发顶、刘海与面颊，未见主要外轮廓断线或明显色阶爬动。刘海内侧细线随遮挡显隐，未见明显反复闪烁。结论仅针对该相机路径和当前分辨率。
