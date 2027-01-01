# Unity 实测待补

目标是 **Unity 6000.3.11f1、Editor 批处理、原始 FBX**。本轮两次 Editor 启动均在许可检查退出，提示 `No valid Unity Editor license found`。已用该版本自带 Roslyn 和 UnityEditor、UnityEngine 程序集编译 [EinsTest.cs](Assets/Editor/EinsTest.cs)。编辑器没有完成 FBX 导入，不能把编译结果或 [simulation.json](simulation.json) 当成 Unity 实测。

## 本轮激活记录

**已尝试 Hub 刷新、serial 激活、username/password 激活，均未取得许可。Unity 实测待补，复现步骤见下。** Hub 未登录，独立 CLI 未安装，Editor 激活在本机缺少输入时停止。没有向服务器提交空序列号或空密码，也没有收到账号密码被拒绝的响应。下表区分本地条件检查和真实进程退出码。

从 Model_test 运行。表中 `E` 指向 `/Applications/Unity/Hub/Editor/6000.3.11f1/Unity.app/Contents/MacOS/Unity`。未记录账号、令牌或密码。

| 顺序 | 执行命令或界面检查 | 退出码 | 观察 |
|---|---|---:|---|
| 1 | `test -d "/Applications/Unity Hub.app"` | 0 | 已安装 |
| 2 | `/usr/libexec/PlistBuddy -c 'Print CFBundleShortVersionString' '/Applications/Unity Hub.app/Contents/Info.plist'` | 0 | Hub 3.17.2 |
| 3 | `test -d "$HOME/Library/Application Support/Unity/licenses"` | 1 | 刷新前目录不存在 |
| 4 | `open -a "Unity Hub"` | 0 | 启动成功。欢迎页显示 Sign in，未登录 |
| 5 | 等待 Hub 初始化后再次执行第 3 步 | 1 | 未生成该缓存目录 |
| 6 | `cd engine_test/unity && "$E" -batchmode -nographics -projectPath "$PWD" -logFile "$PWD/unity.log" -executeMethod EinsTest.Run -quit` | 198 | 许可检查退出，尚未进入 FBX 导入 |
| 7 | `command -v unity` 和 `unity license activate --help` | 1 / 127 | PATH 中没有独立 CLI |
| 8 | 分别执行 `test -n "$UNITY_SERIAL"`、`test -n "$UNITY_EMAIL"`、`test -n "$UNITY_USERNAME"`、`test -n "$UNITY_PASSWORD"` | 各 1 | 当前进程没有这些输入 |
| 9 | `unity license activate --serial "$UNITY_SERIAL" --non-interactive` | 127 | shell 未找到 unity 命令 |
| 10 | `test -n "$UNITY_SERIAL" && test -n "$UNITY_EMAIL" && test -n "$UNITY_PASSWORD" && "$E" -quit -batchmode -serial "$UNITY_SERIAL" -username "$UNITY_EMAIL" -password "$UNITY_PASSWORD"` | 1 | 串联命令在首个 test 停止，未发出激活请求 |
| 11 | `test -n "$UNITY_EMAIL" && test -n "$UNITY_PASSWORD" && "$E" -quit -batchmode -serial -username "$UNITY_EMAIL" -password "$UNITY_PASSWORD"` | 1 | 命名用户路径同样缺少本地输入，Editor 没有启动 |
| 12 | `sh engine_test/unity/run.sh` | 198 | 再次在许可阶段退出，包装脚本保留编辑器原始退出码 |
| 13 | `blender --factory-startup -b Reinforce_Eins_TV.blend --python-exit-code 1 -P work/unity_sim_v7.py` | 0 | 仅降级模拟，输出与上一轮相同 |

Editor 日志中许可客户端返回 404，匹配的授权组和免费授权均为 0，缺少 `com.unity.editor.headless`。最后提示 `No valid Unity Editor license found`。404 是许可客户端状态，198 是本机 Editor 退出码。未将含机器信息的完整日志提交到 Git。

### 需要用户手动执行的命令

Unity Personal 通过 Hub 登录并启用许可。商业授权使用已分配的席位或序列号。请按本机已有方案只选一种方式，优先使用 [Hub 许可界面](https://docs.unity.com/en-us/hub/manage-license)。以下命令只供适用许可的持有人在本机操作，所需变量须由本人安全设置。命令行参数可能对本机其他进程可见，不在聊天、脚本、历史或提交中粘贴真实密码。参考 [Unity 命令行许可说明](https://docs.unity.com/en-us/engine/6000.5/manual/get-started/install-and-upgrade/licenses-and-activation/managing-your-unity-license)。

```sh
# A. Personal 或已有 Hub 许可
open -a "Unity Hub"
# 在 Hub 中登录，检查 Settings > Licenses

# B. 已安装 Unity CLI 且持有可用序列号
unity license activate --serial "${UNITY_SERIAL:?}" --non-interactive

# C. 适用序列号激活的 Editor
E="/Applications/Unity/Hub/Editor/6000.3.11f1/Unity.app/Contents/MacOS/Unity"
"$E" -quit -batchmode -serial "${UNITY_SERIAL:?}" -username "${UNITY_EMAIL:?}" -password "${UNITY_PASSWORD:?}"

# D. 支持命名用户授权的 Editor
"$E" -quit -batchmode -serial -username "${UNITY_EMAIL:?}" -password "${UNITY_PASSWORD:?}"
```

### 导入设置与验证范围

工程显式设定 `ModelImporter.importBlendShapes = true` 和 `ModelImporter.importBlendShapeDeformPercent = true`，保存并重新导入后重新获取 importer 进行断言，并在成功回执中写入读回值。Unity 文档说明关闭后导入的变形百分比会归零。该设置针对文件中的初始值，与运行时 SetBlendShapeWeight 的输入单位分开检查。原 FBX 的中性初始值本身为 0，不能仅凭该值判断开关是否启用。[Unity ModelImporter 文档](https://docs.unity3d.com/cn/6000.0/ScriptReference/ModelImporter-importBlendShapeDeformPercent.html)

本机已确认 Unity 6000.3.11f1 程序集存在该属性，更新后的 C# 编译返回 0。许可阻止了本次运行时读回，故不能把脚本设定标为 Editor 已确认。

## 已有许可证的复跑步骤

工程只用内置模块，无需插件、手工挂脚本、建立场景或另行复制模型。已有已激活的对应编辑器和完整本地仓库时，按以下步骤可在约 10 分钟内完成，首次导入耗时会受机器影响。这个时间是预算，本机未能实测耗时。

1. 保留仓库目录结构。确认 `export/Reinforce_Eins_TV.fbx` 和 `reports/v7/lip_profile.csv` 在仓库根目录下。退出已打开同一工程的 Unity 实例。
2. 在仓库根目录执行以下任一方式。脚本会复制 FBX 到忽略跟踪的 `Assets/Source.fbx`，使用原位于仓库的 CSV。Windows 也可在 Unity Hub 添加 `engine_test/unity` 并打开，等待编译结束后选 **Eins → Run mouth regression**。
3. 查看当前运行生成的 `engine_test/unity/results.json`。确认 version 为实际编辑器版本，输入摘要匹配，samples 共四行，补偿开启两行的 percent 分别为 50、100，且 importBlendShapeDeformPercent 和 passed 均为 true。若进程失败请查 unity.log。许可失败发生在入口执行前，旧回执不能证明本次成功。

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
