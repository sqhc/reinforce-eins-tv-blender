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
