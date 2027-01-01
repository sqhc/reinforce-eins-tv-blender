# Godot 4 口周回归工程

已用 **Godot 4.5.1 stable official、macOS arm64、Metal、Apple M3 Max** 运行。程序从仓库读取 [GLB](../export/Reinforce_Eins_TV.glb) 和 [CSV](../reports/v7/lip_profile.csv)，不需要 Blender 或第三方 Godot 插件。保留目录布局，直接运行主场景。窗口只用于启动图形设备，结果输出到终端和 [results.json](results.json)，然后自动退出。

从仓库根目录执行以下命令。若使用 Godot.app，将 godot 替换为包内的 Contents/MacOS/Godot 路径。

```sh
godot --path engine_test --audio-driver Dummy --rendering-driver metal
```

其他平台可省略 `--rendering-driver metal` 并使用系统图形驱动。本机 `--headless` 的空渲染后端无法取得有效蒙皮骨架，复测时应使用图形设备。Godot 编辑器也可以直接打开 `project.godot` 并运行。验证通过退出码为 0，检查当前输出中的 `passed` 与 GLB、CSV 摘要，避免沿用旧回执。

## 实测结果

| open | 头部补偿 | 中央唇距 mm | 正面中央开口 mm | 内壁采样 |
|---:|---|---:|---:|---:|
| 0.5 | 关 | 1.95992 | 1.00 | 118 |
| 0.5 | 开 | 5.55992 | 3.00 | 588 |
| 1 | 关 | 1.95992 | 1.75 | 379 |
| 1 | 开 | 9.15992 | 6.75 | 1,489 |

对比 Blender 参考值 5.56 / 9.16 和 3.00 / 6.75 mm，补偿后两项绝对误差均小于 0.001 mm。开口的采样步长为 0.25 mm，结果相差 0 格。未补偿时只移动嘴线，头部缺少 Blender 的两个局部位移。半开、全开的唇距分别小 3.60、7.20 mm，可见开口分别小 2.00、5.00 mm。

[基线实测](baseline.json)使用 `1311119` 的原始 GLB，[修正后实测](results.json)使用已烘焙 FaceDemoV5 修正的 GLB。四组实测一致。没有依赖 Unity 许可证或 Blender 模拟值。

## 测量路径

1. [test.gd](test.gd) 使用 GLTFDocument 在运行时导入 89 骨的 GLB，读取 Skeleton3D 的 jaw 姿态以及 GEO-Mouth 上按名查到的 open（索引 1，范围 0–1）。保持绑定姿态，不播放动作。每次赋值后回读权重，并比较骨骼旋转。jaw 的局部四元数约为 (0.971317, 0, 0, 0.237788)，四组相同。它包含骨的原始朝向，附加旋转为 0°。
2. 用绑定坐标匹配 266 条补偿记录，覆盖含材质边界重复点的 342 个顶点。每次从原始坐标计算，先把 w 倍的有符号位移写到 Y，再由 Godot 执行头部蒙皮。无累积位移。
3. 等待绘制帧，使用 Godot 的 `bake_mesh_from_current_blend_shape_mix` 取得嘴线混合结果。Godot 将混合和蒙皮分为两个求值接口，测试在内存中保留原骨索引与权重，将混合位置传给 `bake_mesh_from_current_skeleton_pose`，完成后恢复原资源。头部从同一蒙皮接口读回。未写回资产。
4. 在求值结果上测量唇环中央两点的 Y 差。沿 −Z 投射 161 × 63 条正交射线，取头部或嘴线中最靠前的三角形。只统计头部 M_Mouth / M_Lash 内壁，中央列命中数乘 0.25 mm。结果来自引擎实际网格，和最终材质像素、法线或描边无关。
5. 绑定坐标与补偿表必须匹配。坐标转换、顶点压缩和施加顺序都会影响结果。此工程不把附加 jaw 旋转作为补偿，也不修改 GLB 或 CSV。

## 4.6.x 已验证

实测 Godot 4.6.3 stable official（7d41c59c4），macOS、Apple M3 Max、Vulkan Forward Mobile。与 4.5.1 的 GLB、test.gd、lip_profile.csv 相同。四组读回权重、唇距、可见开口和内壁采样完全相同，两档补偿后的最大差为 0 mm。目标名 open 的索引仍为 1，未修改驱动逻辑。参见 [4.6.3 实测](results_46.json)。

从仓库根目录运行。复测脚本在隔离目录中用原文件副本执行相同的主场景，保留原 4.5.1 回执。需要 Python 3 和可用的图形设备。

```sh
GODOT="/path/to/Godot" sh engine_test/retest_46.sh --rendering-driver vulkan --rendering-method mobile --max-fps 15
```

本机 4.6.3 Metal 也返回相同四组数值，但结束时发生过 SIGSEGV，系统栈包含 RenderingDeviceDriverMetal::shader_cache_free_entry。没有把崩溃进程当作通过依据。上述 Vulkan 命令正常退出。

## Unity Personal 登录后复测

在 Unity Hub 登录并等待授权刷新。从仓库根目录运行 `sh engine_test/unity/run.sh`，读取本次 results.json。脚本在实测通过后自动更新本地[兼容性表](../reports/v7/engine_drive.md)。bb177b1 基线为 Unity 实测待补，Editor 返回 198，[模拟数据](unity/simulation.json)仅作参考。详见[用户操作清单和 198 诊断](unity/README.md)。

## Godot 三阶外观验证

另用 [style.tscn](style.tscn) 加载原 GLB，复用相同的 CSV 驱动，在 open=1 截取 1440 × 1240 的视口，输出[原始截图](godot_open.png)、[并排对照](open_comparison.png)与[采样值](style_samples.json)。从仓库根目录执行下列命令，保留 Blender Open 近景的原有路径。

```sh
godot --path engine_test --audio-driver Dummy --rendering-driver vulkan --rendering-method mobile --quit-after 600 res://style.tscn
```

![Blender 与 Godot 的 Open 正面对照](open_comparison.png)

[实际导出材质和引擎重建规范](../reports/v7/engine_style.md)

## Blender 回归与交付件校验

保留 09b5d2e 的 Blender 工程、export 目录、补偿表、原始驱动脚本和渲染图。另存[本轮验证回执](verification.json)，没有重写冻结版本的导出清单。复核须有对应 Git 历史、Blender 5.2.2、Python 3 和 ffmpeg。以下命令在仓库根目录运行。逐像素摘要比较适用于原图形环境。

```sh
mkdir -p work/backup/v7
blender --factory-startup -b Reinforce_Eins_TV.blend --python-exit-code 1 -P work/engine_style_v7.py
blender --factory-startup -b Reinforce_Eins_TV.blend --python-exit-code 1 -P work/render_v7.py -- --baseline-arc
python3 work/check_engine_v7.py
```

## Godot 4.6.3 变宽描边与右颊测量

[头部](outline_v2/head_comparison.png) · [外套](outline_v2/coat_comparison.png) · [后发](outline_v2/rear_comparison.png) · [右颊](cheek/comparison.png) · [量化方法与结果](../reports/v7/engine_style.md)

仓库已含 [COLOR_0 副本](outline_v2/Reinforce_Eins_TV_outline.glb)，从根目录运行以下两条命令。使用带显示设备的 Godot 4.6.3 Vulkan Mobile。原 [Blender 与固定描边对照](outline/)保留为 bb177b1 基准。

```sh
godot --path engine_test --audio-driver Dummy --rendering-driver vulkan --rendering-method mobile --max-fps 30 --quit-after 600 res://outline.tscn
godot --path engine_test --audio-driver Dummy --rendering-driver vulkan --rendering-method mobile --max-fps 30 --quit-after 600 res://cheek.tscn
```

- outline.tscn 使用 Idle 0 秒、open=1 和原相机，按顺序渲染固定与变宽外壳及单独的描边掩码。输出到 [outline_v2](outline_v2/audit.json)。固定宽度的头、外套 RGB 与基准逐像素比较，附加背面视角使用同次运行的固定宽度对照。
- cheek.tscn 使用原 GLB 并继承 style.tscn 的近景与驱动。在 M_Skin 上测试亮阶阈值，输出到 [cheek](cheek/results.json)。脚本结束前恢复默认 0.72。
- 只有需要重新生成副本时才先运行下面的命令。使用 Blender 5.2.2，在内存中烘焙，检查原始数据一致后只写测试副本与核对记录。原始工程和 export/ 保持不变。

```sh
blender --factory-startup -b Reinforce_Eins_TV.blend --python-exit-code 1 -P work/export_outline_v2.py -- --v7
```
