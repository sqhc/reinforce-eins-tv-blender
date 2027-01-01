# QC / 验收报告 · Reinforce Eins（TV版）v6

Blender 5.2.2 · dsh-blender-plugin 3.0.6

> [当前 v7 回执](v7/README.md)记录口腔几何与最终渲染的两次验收。

> [历史 v6.2 回执](v62/README.md)包含衣物、后发、八种表情的形变后检查及重导入复扫。

> 本页为 v6 历史回执。[v6.1 验收报告](v61/README.md)记录了下述眨眼问题的修复及复测。

> 后续[形变实测](research_v6/README.md)补充了基础网格检查的覆盖范围。DSH 3.0.6 对原始网格返回 pass，但强度为 1 的 blink 在求值后每眼产生 96 个零面积三角形。头部及形态键未修改，问题仍然存在。

## 1. 结论
- audit_scene：**pass**（175 个 mesh，0 缺陷）
- asm_scan：**pass**（175 件 / 2032 对实测）
- asm_gate：**pass**，export_allowed=true
- GLB 与 FBX 重导入：175 GEO mesh、89 骨、5 Action、7 个 morph 对象
- 面部：2 眼球 + 2 虹膜盘 + 4 眼睑 + 2 眨眼盖 + 2 睫毛线；6 根新骨；blink/squint/wide_open/smile/open

## 2. 网格体检（audit_scene，175 个 mesh）
| 指标 | 数值 |
|---|---|
| objects | 175 |
| triangles | 66,916 |
| vertices | 33,760 |
| boundary_edges | 0 |
| nonmanifold_edges | 0 |
| degenerate_faces | 0 |
| loose_verts / loose_edges | 0 / 0 |
| self_intersections | 0 |
| normals_inverted | 0 |
| normals_unknown | 0 |
| analysis_incomplete | 0 |
| state | **pass** |

回执：reports/audit_scene.txt

v5 眼球/虹膜/眨眼盖用封闭实体，避免 v4 之前的 solidify 自交：虹膜盘为前后双面 + 外圈；眨眼盖为前后薄盘；眼睑片单独 solidify。当前 175 件 0 自交。

## 3. 装配扫描（asm_scan，manifest=reports/assembly.json）
| 指标 | 数值 |
|---|---|
| objects | 175 |
| 候选 / 邻近 / 实测 | 1892 / 140 / 2032 |
| clash | **0** |
| contained | **0** |
| float | **0** |
| unresolved | **0** |
| contact | 12 |
| gap | 1264 |
| hidden_ok（组级 allow） | 756 |
| verdict | **pass** |

回执：reports/asm_scan.txt

## 4. 装配门（asm_gate）
| 门 | 状态 | 说明 |
|---|---|---|
| mesh_health | pass | 175 件，0 缺陷 |
| normals | pass | 175 个闭合件法线朝外 |
| clash_all | pass | clash=0/contained=0/float=0/unresolved=0 |
| floaters | pass | 8 个 part 全部可达 |
| interfaces | pass | 7 条接口全部 contact |
| measure | pass | 7 个接口期望在 12 mm 公差内 |
| **总 verdict** | **pass** | **export_allowed=true** |

回执：reports/asm_gate.txt；清单：reports/assembly.json。

### allow 口径
- 8 个逻辑组；组级 allow max_depth 120 mm / max_volume 2e7。
- 新增眼睑/眼球/虹膜/眨眼盖/睫毛的互叠登记在 P-Head 组内；证明没有未登记 clash/float，不是逐对工艺证书。

## 5. 前后复测与导出

| 指标 | v5（06b20dc） | v6 |
|---|---:|---:|
| audit_scene，启用自交 | pass | pass |
| asm_scan | pass | pass |
| 实测对数 | 1875 | 2032 |
| 组内或组间允许重叠 | 712 | 756 |
| 接触 / 间隙 | 4 / 1159 | 12 / 1264 |
| 冲突 / 包含 / 浮空 / 未判定 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| asm_gate（严格） | pass，允许导出 | pass，允许导出 |
| GLB 骨 / Action / morph 对象 | 89 / 5 / 7 | 89 / 5 / 7 |
| FBX 骨 / Action / morph 对象 | 89 / 48 / 7 | 89 / 5 / 7 |

v5 历史回执列出的实测对数为 1884。本表取自相同环境重新打开已保存工程后的结果，基线文件见 [baseline_v5](baseline_v5)。两版均覆盖 175 个网格，分组、7 个接口、36 条允许重叠规则和上限未变。

v5 的 FBX 重导入生成了 6 组动作，每组包括骨架和 7 个静态形态键数据块。v6 在导出进程中只遍历 5 个 Action，关闭额外 NLA 导出，保留骨骼关键帧，允许 Blender 简化恒零曲线。Blender 5.2 的 FBX 导出器在 All Actions 模式强制保留常量曲线，因此 work/export_v6.py 仅在本次调用期间覆盖该选项。更换 Blender 版本后请重跑验证。

原文件保留 IK、驱动器和 5 段动作。导出前对 289 帧逐帧烘焙并比较 89 根骨骼的矩阵，最大元素误差 9.54 × 10⁻⁷。所有帧中 12 个形态键通道均为中性。验收使用全新空场景，GLB 导入关闭额外骨显示辅助球。两种格式都验证了骨架层级、动作名、7 个对象各自的键名与 4 张贴图。详见 [烘焙记录](bake_v6.json) 和 [重导入结果](verify_v6.json)。

## 6. 视觉与表情

- [8 格表情](../render/final/expression_sheet_v6.png)全部通过按钮驱动逻辑的 0、0.37、1 三档强度测试。逐一检查 12 个输出，包括切换后应归零的通道。强度为 1 时逐预设执行的 [audit_scene](presets_v6.json) 全部通过。
- [原画对照](../render/final/compare_ref.png)、[四视图](../render/final/contact_sheet.png)、[绑定测试](../render/rig/pose_sheet.png)、转台与二次运动视频均已更新。
- 仍使用 v5 的眨眼盖与简单嘴线，轻微微笑和张口没有口腔内部。三阶光照仅在 EEVEE 渲染中生效。验收不覆盖所有姿态间的布料碰撞。

## 7. 复现

见 [README](../README.md#4-复现)。[文件清单](../export/manifest.json)包含交付件大小与校验值。
