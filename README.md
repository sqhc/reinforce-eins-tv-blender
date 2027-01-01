# Reinforce Eins（TV版）· DSH × Blender 建模交付（v7 · 局部口腔与三阶边缘过渡）

这是用 **Blender 5.2.2 + dsh-blender-plugin v3.0.6** 从零制作的《魔法少女リリカルなのはA's》角色 **Reinforce Eins（リインフォース）TV版** 风格化 3D 展示模型。

- v2：补回双手/手指，加腿/手 IK 控制、20 根手指/拇指骨、4 根裙骨。
- v3：黑高跟踝鞋（非靴）+ 角色左短右长不对称袜。
- v4：70 根独立羽毛 + 4 片翼底膜；jaw/brow 表情骨；弹簧-阻尼二次物理；8 格 IK 手调。
- v5：球面眼球 + 虹膜/瞳孔盘 + 4 片眼睑 + 2 片眨眼盖 + 上睫毛线；Pupil_L/R 视线骨 + Lid_Up/Dn_L/R 眼睑骨；blink / squint / wide_open / smile / open 形态键；新增 FaceDemoV5 动作。

- v6 在 v5 文件上原位修改，增加 8 个表情预设、强度控制与可选按钮面板，调整服饰、羽毛和发束，修复 FBX 重复生成 Action 的问题。

- v6.1 原位分开七束后发，用右侧衣摆骨在五段动作中提前避让，修正双眼 blink 目标的厚度与覆盖范围。渲染采用单 Sun、冷色三阶和渲染专用描边。

- v6.2 修正五段动作中的衣物分层、半闭眼双线和后发穿插。八种表情增加求值网格检查，GLB 和 FBX 各自复扫 289 帧。

- v7 在 GEO-Head 内原位构建唇缘和封底口腔。保留原有七个形态键对象，嘴线继续由 smile 和 open 控制。三阶分界增加 0.02 宽的局部过渡。

![v7 中性主视觉](render/v7/neutral.png)

**[v7 验收与使用说明](reports/v7/README.md)** · [张口近景](render/v7/open.png) · [腔体细节](render/v7/open_detail.png) · [半闭眼](render/v7/blink_half.png) · [30 帧对照](render/v7/rotation.png) · [局部转台](render/v7/detail.mp4)

在 Blender 里选 Open 并将 Intensity 设为 1 即可检查口腔。导出后保留口腔几何和原有下颌动作。引擎中将同一个 open 值传给嘴线和蒙皮前唇缘位移，保留动作原有的 jaw 角度。仅旋转下颌会使可见开口偏大。

[Godot 4 与 Unity 驱动示例](reports/v7/engine_drive.md) · [牙列和舌头可见性评估](reports/v7/teeth_tongue_assessment.md) · [289 帧动态回归与嘴线修正](reports/v7/dynamic.md)

[Godot 4.5.1 / 4.6.3 实测](engine_test/README.md) · [Unity 复测工程](engine_test/unity/README.md) · [引擎侧三阶材质与描边](reports/v7/engine_style.md) · [头部对照](engine_test/outline/head_comparison.png) · [外套对照](engine_test/outline/coat_comparison.png) · [姿态独立性审计](reports/v7/pose_independence.md) · [Neutral 近景](render/v7/neutral_close.png) · [Open 近景](render/v7/open_close.png)

### v6.2 历史预览

**[v6.2 实施与验收报告](reports/v62/README.md)** · [半闭眼](render/v62/half_0.png) · [衣物检查图](render/v62/garments.png) · [局部旋转](render/v62/detail.mp4)

![v6.2 半闭眼三视角](render/v62/eyes.png)

> 源工程的五根外套骨和一根后发骨使用未打键的共用姿态。手动清空姿态后可运行 [恢复脚本](work/restore_pose_v62.py)。导出的五段动作已烘焙这些位移。外部引擎手动控制 blink 时，在值达到 0.45 时隐藏两侧独立上睫毛，低于该值时恢复。

### v6.1 历史预览

**[v6.1 实施与验收报告](reports/v61/README.md)** · [半闭眼](render/v61/blink_half.png) · [30 帧对照](render/v61/rotation.png) · [局部慢转](render/v61/detail.mp4) · [整圈转台](render/v61/orbit.mp4)

> 设计取向：TV 版（头侧羽饰、无高光红瞳、两对黑羽、黑裙金边）。不是 Movie 2nd A's，也不是 Reinforce II。

## v6 历史研究（实施前）

- [约束冲突与分阶段实施方案](reports/research_v6/constraints.md) 单独列出了需要先确认的形态键和拓扑变更。
- [连续眼睑、口腔、分束与衣摆实验](reports/research_v6/README.md) 包含斜侧面眨眼图、289 帧相交统计与两条 IK 过渡对照。实验未写入交付模型。
- 原 v6 的基础网格审计通过，但 `blink=1` 时求值后的眨眼盖前后重合，每眼出现 96 个零面积三角形。v6.1 已消除这 192 个零面积三角形，见[形变后检查](reports/v61/blink.json)。

## 1. 先看什么

当前效果请看 render/v7，下表中其他渲染目录保留旧版样张以供对照。

| 文件 | 内容 |
|---|---|
| [表情表](render/final/expression_sheet_v6.png) | 8 格，按面板顺序，Intensity = 1 |
| render/face/v6_neutral.png 等 | 单张 800×800 面部测试 |
| render/final/expression.png | 中性面部主图（800×800） |
| render/final/portrait.png / hero.png | 半身/主视觉（EEVEE 三阶明暗） |
| render/final/contact_sheet.png | 四视图拼图 |
| render/final/lower_body.png | 鞋/不对称袜特写 |
| render/rig/pose_sheet.png | 8 格绑定测试（含 IK 深蹲/过顶） |
| render/anim/turntable.mp4 | 2s 转台 |
| render/anim/secondary.mp4 | 2s 头发/外套/裙二次物理 |
| Reinforce_Eins_TV.blend | 可编辑工程（175 网格、89 骨、5 段 Action、7 个 morph 对象） |
| export/Reinforce_Eins_TV.glb | 175 GEO mesh、89 骨、5 Action、7 个带形态键对象 |
| export/Reinforce_Eins_TV.fbx / .obj / .mtl | FBX / 静态 OBJ |
| spec.json / spec.md | 尺寸、部件、绑定、面部规格 |
| reports/verify_v6.json / presets_v6.json | 骨架、权重、预设、导出重导入验证 |
| reports/ | audit / asm_scan / asm_gate 回执、QC、绑定报告、md5 |
| work/ | 可重跑脚本 |

## 2. 打开与使用

1. 用 Blender 5.2.x 打开 Reinforce_Eins_TV.blend。
2. 选中 RIG-Reinforce，进入 Pose Mode。
3. Action Editor：Idle / WingFlap / FaceDemo / FaceDemoV5 / SecondaryFlow。
4. 第 1 帧是接近 rest 的 A-pose；网格都有 Armature 修改器。

### 一键表情

选中 `RIG-Reinforce`，在 **Object Properties → Custom Properties** 里切换整数 `Expression`，用 `Intensity` 在 0 与 1 之间调节强度。默认值分别为 0 和 1。驱动器保存在文件里，无需启用 Python 自动运行。

需要带名称的按钮时，在 Blender 文本编辑器中打开内嵌的 `Eins Expressions.py`，运行一次（Alt+P），在 3D 视图按 N 打开 **Eins → Expressions**。也可将 [work/expressions.py](work/expressions.py) 作为本地插件安装并启用。两种方式任选一种。

| Expression | 按钮 | 强度为 1 时的形态键 |
|---:|---|---|
| 0 | Neutral · 中性 | 全部归零 |
| 1 | Blink · 闭眼 | blink = 1 |
| 2 | Squint · 眯眼 | squint = 1 |
| 3 | Wide · 睁大 | wide_open = 1 |
| 4 | Smile · 微笑 | smile = 1 |
| 5 | Open · 张口 | open = 1 |
| 6 | Joy · 喜悦 | smile = 1，squint = 0.5 |
| 7 | Surprise · 惊讶 | wide_open = 1，open = 0.8 |

每个通道的输出等于表中系数乘以强度，未列出的通道为 0。按钮保留当前强度。切换时不会清空姿态、切换动作或修改 Pupil、Lid、jaw、brow。给属性打关键帧时，建议对编号使用常量插值，对强度使用渐变。现有 5 段动作保留 v5 的骨骼动画。

![v6 历史预设实测](render/final/expression_sheet_v6.png)

### 画面与服装

Blender 采用 EEVEE、Standard 和三阶明暗。银紫发色、无高光红瞳、黑蓝布料与暖金饰边取自仓库内的 TV 版参考图。白色短披肩边线、菱形胸饰、腰带、分片裙襟、外扩的金边长摆和手套装饰均沿用现有对象。后发延长，头侧羽饰扇开，翼底膜缩进羽尖内。对照见 [服装图](render/final/compare_ref.png) 与 [四视图](render/final/contact_sheet.png)。

### 骨架（89 骨）
- 原有 83 骨：躯干、手臂、腿、翼、头发、外套、裙、手指、jaw、brow_L/R、IK 控制。
- v5 新增：
  - Pupil_L / Pupil_R：视线骨（眼球 + 虹膜盘 100% 权重）
  - Lid_Up_L / Lid_Up_R / Lid_Dn_L / Lid_Dn_R：眼睑骨（上/下眼睑 100% 权重）
- FaceDemoV5 对 jaw/brow/Pupil/Lid 骨做 1–42 帧表情示例。

### 眼睛系统（v5）
- GEO-Eyeball_L/R：椭球眼球（约 48×27×16 mm），白 sclera。
- GEO-Iris_L/R：贴合眼球前表面的虹膜/瞳孔薄盘；红色虹膜 + 黑色瞳孔，无高光（TV 版）。
- GEO-Eyelid_Up/Dn_L/R：4 片贴合眼球的肤色眼睑；上眼睑带黑色睫毛边。
- GEO-BlinkLid_L/R：2 片隐藏式眨眼盖；平时藏在头内，blink 形变到眼前，闭合眼睛。
- GEO-Lash_Up_L/R：上睫毛线。
- 形态键：
  - 眼睑：squint、wide_open
  - 眨眼盖：blink
  - 嘴：smile、open
- 表情通过上面的两个自定义属性控制。视线、眼睑骨仍可单独旋转。

### 导出

GLB 和 FBX 保留 5 个动作与 7 个 morph 对象。导出进程对 289 帧的 IK 结果做可视烘焙，核对骨矩阵后输出。原动作中的 12 个形态键通道恒为 0，按中性值固化，目标仍可在引擎中驱动。若加入随时间变化的表情，脚本会中止以防误丢动画。表情按钮、驱动器和 IK 控制逻辑留在 Blender。

EEVEE 的光照分段仅在 Blender 内生效。GLB / FBX 使用 Principled 材质与内嵌贴图。静态 OBJ 需要同目录的 MTL 和 4 张 PNG。

## 3. 验收

[当前 v7 验收报告](reports/v7/README.md)、[v6.2 验收报告](reports/v62/README.md)及[历史 v6.1 回执和逐帧残留清单](reports/v61/README.md)涵盖 289 帧、双眼求值检查和 GLB / FBX 重导入。下表为历史数据。

| 检查 | v5 复测 | v6 |
|---|---|---|
| audit_scene（含自交） | pass | pass |
| 网格 / 顶点 / 三角面 | 175 / 33,760 / 66,916 | 175 / 33,760 / 66,916 |
| 边界 / 非流形 / 退化 / 孤点 / 孤边 / 自交 / 反向法线 | 全 0 | 全 0 |
| asm_scan（实际测试对数） | pass，1,875 | pass，2,032 |
| clash / contained / float / unresolved | 全 0 | 全 0 |
| asm_gate，export_allowed | pass，true | pass，true |
| GLB 重导入（骨 / Action / morph 对象） | 89 / 5 / 7 | 89 / 5 / 7 |
| FBX 重导入（同上） | 89 / 48 / 7 | 89 / 5 / 7 |

详见 [复测说明](reports/qc_report.md)、[v5 基线](reports/baseline_v5)、[v6 重导入](reports/verify_v6.json)。组级允许重叠的范围和阈值沿用 v5，场景检查覆盖交付姿态，另对 8 个预设逐一做网格审计。极端动作仍可能出现衣物穿插。

## 4. 复现

使用 Blender 5.2.2、dsh-blender-plugin 3.0.6。插件默认位于 `~/.dsh/profiles/desktop/node_modules/dsh-blender-plugin`，其他位置可设置 `DSH_BLENDER_PLUGIN` 指向插件根目录。生成拼图需要 Python 3.10+ 与 Pillow 10.1+，视频需要 ffmpeg。后续改进和研究文件统一放在 Model_test 仓库内，离线 Git 增量包仅作本地备份。以下命令从仓库根目录执行，重新生成时会覆盖交付文件，建议在干净的工作副本中运行。

### v7 构建与复验

在 Model_test 根目录执行。仅复验时会刷新回执和导出件，保留原工程和预览。全量构建从 `2f30816` 提取旧工程，在阶段一通过后应用材质过渡，再完整验证一次。默认使用 macOS 的 Blender，可用 BLENDER 指定其他可执行文件。

```sh
sh work/build_v7.sh verify
# 如需从 v6.2 重新构建并渲染全部 v7 图，再执行以下命令
sh work/build_v7.sh build
```

### v6.2 历史构建与复验

以下为旧版流程，会覆盖当前模型，请在单独的旧版副本中执行。

```sh
set -e
B=/Applications/Blender.app/Contents/MacOS/Blender
MODEL=Reinforce_Eins_TV.blend
D=work/backup/v62
mkdir -p "$D" reports/v62 render/v62
run_v62() {
    "$B" --factory-startup -b "$1" --python-exit-code 1 -P "work/$2.py" -- "$3"
}

# 从固定的 v6.1 输入构建。已有 v6.2 时可跳到复验段。
git show "5de6078:$MODEL" > "$D/v61.blend"
previous=v61
for action in Idle WingFlap FaceDemo FaceDemoV5 SecondaryFlow
do
    run_v62 "$D/$previous.blend" upgrade_v62 "$action"
    previous=$action
done
run_v62 "$D/SecondaryFlow.blend" lashes_v62 --install
run_v62 "$D/v61.blend" hair_v62 hair_v61
run_v62 "$D/lashes.blend" hair_v62 hair_pre
run_v62 "$D/lashes.blend" hair_v62 correct
run_v62 "$D/v61.blend" verify_v62 reference
cp "$D/v62.blend" "$MODEL"

# 复验、烘焙、重新导入
"$B" --factory-startup -b "$MODEL" --python-exit-code 1 -P work/make_manifest.py -P work/check_scene.py -P work/check_expressions.py
run_v62 "$MODEL" verify_v62 validate
run_v62 "$MODEL" lashes_v62 audit
run_v62 "$MODEL" export_v6 --v62
run_v62 "$MODEL" verify_v62 glb
run_v62 "$MODEL" verify_v62 fbx

# 用相同相机制作前后对照
git show "5de6078:$MODEL" > "$D/v61.blend"
run_v62 "$D/v61.blend" render_v62 --before
run_v62 "$MODEL" render_v62 after
python3 work/compose_v62.py
python3 work/compose_v61.py --v62
python3 work/finalize_v6.py --v62
```

### v6.1 历史构建

下列命令仅供历史复现，在独立副本中执行会生成旧版文件。

```sh
set -e
B=/Applications/Blender.app/Contents/MacOS/Blender
MODEL=Reinforce_Eins_TV.blend

# 重新构建 v6.1 时执行。只复验当前文件时可跳到下方检查段。
D=work/backup/v61
mkdir -p "$D"
git show "a0483f3:$MODEL" > "$D/v6.blend"
run_blender() {
    "$B" --factory-startup -b "$1" --python-exit-code 1 -P "$2" -- "$3"
}
run_blender "$D/v6.blend" work/upgrade_v61.py a1
run_blender "$D/a1.blend" work/upgrade_v61.py a2
run_blender "$D/a2.blend" work/upgrade_v61.py b
run_blender "$D/b.blend" work/style_v61.py style
run_blender "$D/v6.blend" work/verify_v61.py reference
cp "$D/$MODEL" "$MODEL"

# 检查、烘焙导出、独立重导入。保留 v6 的原始 verify_v6.json 作对照。
"$B" --factory-startup -b "$MODEL" --python-exit-code 1 -P work/make_manifest.py -P work/check_scene.py -P work/check_expressions.py
"$B" --factory-startup -b "$MODEL" --python-exit-code 1 -P work/verify_v61.py -- validate
"$B" --factory-startup -b "$MODEL" --python-exit-code 1 -P work/export_v6.py -- --v61
"$B" --factory-startup -b "$MODEL" --python-exit-code 1 -P work/verify_v61.py -- imports
"$B" --factory-startup -b "$MODEL" --python-exit-code 1 -P work/render_v61.py
python3 work/compose_v61.py
python3 work/finalize_v6.py --v61
```

基线来自提交 `06b20dc` 的完整工程和原始导出件。复测时在独立的 v5 副本里放入 v6 的 work 脚本，先运行 `make_manifest.py`，再分别对 `check_scene.py` 和 `verify_v6.py` 传入 `-- --baseline`。请保留正式仓库的基线回执用于对照。

### v5 历史构建顺序

以下仅用于查阅原始建模过程。旧的建模、渲染和导出脚本可能重建对象或保存旧状态，v6.1 迁移请使用上面的命令。

1. build_body.py / build_head.py / build_hair.py
2. build_outfit.py → fix_legwear.py
3. build_hands.py / build_wings.py / build_feathers.py
4. build_rig.py / add_shoulders.py / rig_upgrade.py / reweight.py
5. anim.py
6. add_face.py（jaw/brow）
7. build_face_v5.py（眼球/眼睑/视线骨/形态键）
8. add_face_action.py（FaceDemoV5）
9. add_secondary.py
10. render_final.py / render_poses.py / render_face_v5.py / compose.py / compose_face_v5.py
11. render_turntable.py / render_secondary.py
12. make_manifest.py / export_assets_final.py / write_spec.py / finalize.py

注意：Kimi 提供的 work/improve_face_v5.py 未作为最终实现（其 API/骨架位置/形态键逻辑会失败）；最终实现是 build_face_v5.py。

## 5. 限制（诚实说明）

- 眼睛是风格化 3D 椭球，不是写实解剖眼球；从侧面仍能看到眼球体积，不是原画的纯平面眼。
- blink 用隐藏式眨眼盖形态键实现，不是眼睑皮肤连续变形；眼睑 4 骨存在并有权重，但 FaceDemoV5 主要是示例姿态。
- squint/wide_open 是眼睑片的整体位移，不是精细眼睑肌肉；极端表情仍需手调。
- 嘴线保留 smile / open 两个形态键。头部有唇缘与封底口腔，没有独立牙齿、舌头或音素系统。
- GLB 中含 morph 目标，但动画仍以骨骼 Action 为主；形态键动画需在引擎/Blender 中自行 K 帧。
- 头发/外套/裙二次物理是弹簧-阻尼，不是碰撞布料；深蹲仍可能穿插。
- 逐根羽毛是程序化实体叶片，不是羽枝级写实羽毛。
- 外部 glTF-Validator 仍未跑通（插件 runner 返回空 info），使用 Blender glTF 重导入替代。
- 参考图仅个人同人练习；请勿商用或二次分发角色版权素材。

## 6. 角色判定依据

网上资料（アニヲタWiki「リインフォース」）记载：TV 版保留头部羽饰、瞳孔无高光；剧场版去掉头部羽饰并给瞳孔加高光。因此按 TV 版处理：头侧羽饰、无高光红瞳、两对黑羽、黑裙金边、白包边、长外套金边与深色内衬、无指手套、不对称袜（角色左短右长）、黑色高跟踝鞋（非靴）。来源：https://w.atwiki.jp/aniwotawiki/pages/27595.html
