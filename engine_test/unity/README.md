# Unity 实测待补

目标是 **Unity 6000.3.11f1、Editor 批处理、原始 FBX**。本机两次启动均在许可检查退出，提示 `No valid Unity Editor license found`。已用该版本自带 Roslyn 和 UnityEditor、UnityEngine 程序集编译 [EinsTest.cs](Assets/Editor/EinsTest.cs)。编辑器没有完成 FBX 导入，不能把编译结果或 [simulation.json](simulation.json) 当成 Unity 实测。

## 已有许可证的复跑步骤

工程只用内置模块，无需插件、手工挂脚本、建立场景或另行复制模型。已有已激活的对应编辑器和完整本地仓库时，按以下步骤可在约 10 分钟内完成，首次导入耗时会受机器影响。这个时间是预算，本机未能实测耗时。

1. 保留仓库目录结构。确认 `export/Reinforce_Eins_TV.fbx` 和 `reports/v7/lip_profile.csv` 在仓库根目录下。退出已打开同一工程的 Unity 实例。
2. 在仓库根目录执行以下任一方式。脚本会复制 FBX 到忽略跟踪的 `Assets/Source.fbx`，使用原位于仓库的 CSV。Windows 也可在 Unity Hub 添加 `engine_test/unity` 并打开，等待编译结束后选 **Eins → Run mouth regression**。
3. 查看当前运行生成的 `engine_test/unity/results.json`。确认 version 为实际编辑器版本，输入摘要匹配，samples 共四行，补偿开启两行的 percent 分别为 50、100，且 passed 为 true。若进程失败请查 unity.log。许可失败发生在入口执行前，旧回执不能证明本次成功。

macOS 默认安装路径直接运行

```sh
sh engine_test/unity/run.sh
```

其他安装路径使用以下命令

```sh
UNITY="/path/to/Unity" sh engine_test/unity/run.sh
```

Windows PowerShell 可执行

```powershell
$project = (Resolve-Path "engine_test/unity").Path
$editor = "C:\Program Files\Unity\Hub\Editor\6000.3.11f1\Editor\Unity.exe"
& $editor -batchmode -nographics -projectPath $project -executeMethod EinsTest.Run -quit -logFile "$project\unity.log" | Out-Host
if ($LASTEXITCODE -ne 0) { throw "Check unity.log" }
Get-Content "$project\results.json"
```

## 权重和顺序

Unity 的单帧目标通常 0 表示无影响，100 表示完全影响。范围与模型定义有关，程序先检查导入的 open 满权重为 100。旧版或启用 Legacy Clamp 的工程可能自动限制权重，Unity 6 的 `legacyClampBlendShapeWeights` 设为 false 时允许越界。不能只根据主版本推断钳制行为。详见 [Unity Blend Shapes 手册](https://docs.unity3d.com/es/2021.1/Manual/BlendShapes.html)、[Unity 6 权重设置](https://docs.unity3d.com/kr/6000.0/ScriptReference/PlayerSettings-legacyClampBlendShapeWeights.html)、[SetBlendShapeWeight](https://docs.unity3d.com/cn/current/ScriptReference/SkinnedMeshRenderer.SetBlendShapeWeight.html)。

```csharp
float pct = Mathf.Clamp(weight * 100f, 0f, 100f);
mouth.SetBlendShapeWeight(key, pct);
float w = mouth.GetBlendShapeWeight(key) / 100f;
```

按末段名称定位 open，保持 jaw 原姿态。通过 266 个绑定点检查 FBX 轴向和单位，未全部命中即失败。头部从绑定位置加 `w × delta_up_m`，重复点也要处理。嘴线权重和头部位移都在蒙皮前设置，随后调用两个 SkinnedMeshRenderer 的 BakeMesh，转换到同一米制坐标。按 161 × 63 射线窗口、0.25 mm 间隔，区分头部内壁和遮挡嘴线。程序只创建临时实例和求值缓冲，不保存模型或场景。

## 降级结果，仅 Blender 模拟

[模拟脚本](../../work/unity_sim_v7.py)重新导入 FBX，按百分比、形态键差值和蒙皮前头部补偿的顺序计算。静态绑定姿态下蒙皮矩阵为单位阵。本次模拟不能验证 Unity 实际 FBX 轴变换、材质槽映射、权重读回或 BakeMesh 管线。

| 输入 | 写入百分比 | 仅嘴线，唇距 / 可见开口 mm | 补偿后，唇距 / 可见开口 mm | Blender 基准 mm |
|---:|---:|---|---|---|
| 0.5 | 50 | 1.96 / 1.00 | 5.55992 / 3.00 | 5.56 / 3.00 |
| 1 | 100 | 1.96 / 1.75 | 9.15992 / 6.75 | 9.16 / 6.75 |

不乘 100 且用错误百分比回读同步头部时，0.5 和 1 的可见开口均为 0。只设嘴线而省略头部补偿，开口小 2.00 / 5.00 mm。使用上述百分比和同一 CSV，模拟误差小于 0.001 mm。额外将 −0.25、1.25 直接写成 −25%、125%，不自动钳制的线性外推唇距为 0.15998、10.95998 mm。脚本主动钳制至 0%、100% 后为 1.95992、9.15992 mm。越界例只用于诊断。

```sh
blender --factory-startup -b Reinforce_Eins_TV.blend --python-exit-code 1 -P work/unity_sim_v7.py
```
