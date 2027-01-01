# v7 全动作动态回归

修正前的基线为 `1311119`。按动作本身逐帧求值，保留共用姿态。与原动作一致，289 帧的 open 都为 0，FaceDemo 和 FaceDemoV5 仍独立控制 jaw。这里检查原动作，外部手动张口另见[驱动验证](engine_drive.md)。

**衣物、后发、头部自交和口腔内壁交叉均为 0 帧。** 嘴线与头部表面相交从 4 帧降到 0 帧。工程没有可定位的舌骨，不能将真实舌骨检查记为通过。

| Action | 检查帧 | 头部自交 | 内壁与其他对象 | 下颌骨段与口周 | 外唇与嘴线 | 衣物 | 后发 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Idle | 1–72 | 0 | 0 | 0 | 0 | 0 | 0 |
| WingFlap | 1–31 | 0 | 0 | 0 | 0 | 0 | 0 |
| FaceDemo | 1–48 | 0 | 0 | 0 | 0 | 0 | 0 |
| FaceDemoV5 | 1–42 | 0 | 0 | 0 | 0 | 0 | 0 |
| SecondaryFlow | 1–96 | 0 | 0 | 0 | 0 | 0 | 0 |
| 合计 | 289 | 0 | 0 | 0 | 0 | 0 | 0 |

## 已修正的历史接触

`GEO-Head` × `GEO-Mouth` 在[修正前](dynamic_before.json)的 FaceDemoV5 第 **25–28 帧**分别有 90、94、90、68 对相交三角形。涉及 roll、crest、lip 外表面的连接面，未触及内壁。这里统计表面相交，三角形对数不能解释成穿透深度。头部没有独立的下颌网格，下巴随 jaw 变形，已包含在整头自交检查中。

v6.2 的衣物与头发零帧标准没有覆盖这个面部对象对。本次用 `2f30816` 的原始工程重新测量头部全表面与嘴线，按相同对象对逐帧取差集。基线没有口腔，不能把两版的具体三角面当作同一个面。

| Action | v6.2 头部与嘴线相交帧 | 1311119 相交帧 | 修正后相交帧数 |
|---|---|---|---:|
| Idle | 1–72 | 无 | 0 |
| WingFlap | 1–31 | 无 | 0 |
| FaceDemo | 1–4、20–29、43–48 | 无 | 0 |
| FaceDemoV5 | 1–6、23–32、37–42 | 25–28 | 0 |
| SecondaryFlow | 1–96 | 无 | 0 |
| 合计 | 241 帧 | 4 帧 | 0 |

只调整 FaceDemoV5 原有 jaw 的 X 旋转曲线。原工程的 FaceDemoV5 是 1–42 帧，FaceDemo 是 1–48 帧。保留动作长度，并将 FaceDemoV5 检查延伸至第 48 帧。最后 6 帧为末值外推，不计入原动作的 289 帧。另在 24–29 帧间每 1/16 帧检查一次，81 次均为 0。

| 帧 | 原角度 | 新角度 | 相交三角形对 |
|---|---:|---:|---:|
| 24 | −0.1250° | −0.1250° | 0 → 0 |
| 25 | −1.4844° | −0.4377° | 90 → 0 |
| 26 | −2.0000° | −0.4800° | 94 → 0 |
| 27 | −1.7852° | −0.4771° | 90 → 0 |
| 28 | −1.2187° | −0.4662° | 68 → 0 |
| 29 | −0.4180° | −0.4180° | 0 → 0 |

下颌反向旋转时嘴线压入唇外表面。按 0.1° 步长单独测试，−0.6° 时有接触，−0.5° 无接触。第 26 帧改用 −0.48°，两侧在 24、29 帧分割原贝塞尔曲线并保留边界斜率。这一段外的采样角差不超过 0.000002°。保留嘴线可见性与所有其他动画通道。Open 1 的中央唇距和可见开口仍为 9.159923、6.75 mm，变化均为 0。

[修正参数和检查结果](jaw_fix.json) · [修正脚本](../../work/jaw_v7.py) · [三种文件的几何与蒙皮对照](geometry_check.json)。GLB、FBX 烘焙重导入后也分别检查 289 帧，头部与嘴线相交均为 0。

## 检查范围

- 头部在变形后按三角面建立 BVH，检查全部不共顶点的面。另用八圈和封底中心共 321 点所涉及的 658 个三角面，逐帧对其余 174 个网格求交，共 50,286 次对象对检测。按外表面和内壁材质分列，没有豁免原嘴线。
- 骨骼以求值后的头尾有限线段对口周投射。jaw、neck 均为 0 帧命中。沿每条线段等距取 65 个点，每点到口周最近三角面的距离中，jaw 最小 37.13 mm，neck 最小 59.64 mm。骨段距离不代表皮肤厚度。
- **舌骨位置未定义**。没有 hyoid 骨、对应网格或指定坐标。另测 jaw 末端到 neck 上端的连线，289 帧均未命中，采样最小距离 38.53 mm，出现在[修正前](dynamic_before.json)的 FaceDemoV5 第 26 帧。这是两根现有骨骼之间的空间检查，不能推定真实舌骨的位置或间隙。
- 衣物逐帧使用 v6.2 的 5 件衣物与 6 个肢体或鞋袜的 30 对、衣物互相 10 对，共 11,560 次。另检查 5 件衣物各自的自交。后发 7 束逐帧对外套 4 片、肩部 2 件、翼 74 件，共 161,840 次。沿用原始三角形重叠判据。检查限于原动作整数帧，不包含子帧、任意动作混合或新表情叠加。

[当前逐动作数据与对象清单](dynamic.json) · [v6.2 同口径基线](legacy_mouth.json) · [扫描脚本](../../work/dynamic_v7.py)

## 复现检查

在仓库根目录使用 Blender 5.2.2。脚本只在内存求值或重导入，写入报告目录，不保存工程。已含历史基线回执。若要从头复算历史基线，在以下命令前用 `git show 2f30816:Reinforce_Eins_TV.blend` 输出到一个独立的本地备份文件，并运行 `blender --factory-startup -b 备份文件.blend --python-exit-code 1 -P work/dynamic_v7.py -- legacy`。脚本核对历史工程的 SHA-256。

```sh
blender --factory-startup -b Reinforce_Eins_TV.blend --python-exit-code 1 -P work/engine_v7.py
blender --factory-startup -b Reinforce_Eins_TV.blend --python-exit-code 1 -P work/occlusion_v7.py
blender --factory-startup -b Reinforce_Eins_TV.blend --python-exit-code 1 -P work/dynamic_v7.py
blender --factory-startup -b Reinforce_Eins_TV.blend --python-exit-code 1 -P work/pose_v7.py
blender --factory-startup -b Reinforce_Eins_TV.blend --python-exit-code 1 -P work/check_jaw_v7.py
python3 work/finalize_v6.py --v7
```
