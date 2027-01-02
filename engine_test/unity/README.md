# Unity Personal 登录后复测

## 用户操作清单

1. 打开 Unity Hub，登录持有 Unity Personal 许可证的账号。
2. 等待 Hub 完成 entitlement 刷新，通常需要数秒。在 Settings → Licenses 确认许可有效。关闭本工程的其他 Editor 窗口。
3. 从仓库根目录运行以下命令。需要 Python 3 和 Unity Editor，默认使用 macOS 的 6000.3.11f1。

```sh
sh engine_test/unity/run.sh
```

4. 脚本在启动 Editor 前检查下方的个人缓存。检查通过后自动导入 FBX 副本，开启并回读 `importBlendShapeDeformPercent = true`，把 open=0.5 和 1 分别写为 50 和 100，测量中央唇距与正面可见开口，写入 `engine_test/unity/results.json`。两档补偿误差均小于 0.5 mm、版本与输入校验通过后，自动更新本地 [engine_drive.md](../../reports/v7/engine_drive.md) 兼容性表。脚本不提交或推送。
5. 若提示未检测到有效缓存，请到 Hub 的「许可证」页面点击「刷新」。仍未更新时，完全退出 Hub，再重新打开并确认登录账号。再次运行同一命令。参见 [Unity Hub 许可证管理](https://docs.unity.com/en-us/hub/manage-license)。
6. 如果缓存检查通过但 Editor 返回 198，脚本再次显示缓存路径、UpdateDate 和 UTC 时间，并保留退出码 198。请核对系统时间及 Hub 中的授权状态。脚本不打印许可证全文，不发起命令行激活。

### 缓存位置和版本排查

- macOS 个人缓存为 `~/Library/Unity/licenses/UnityEntitlementLicense.xml`。本机在这里找到了 XML，脚本只用此文件判断是否可以启动。
- 系统级文件还可以检查 `/Library/Application Support/Unity/`。这是不同的目录，不能用目录存在代替个人缓存检查。
- 本项目把 UpdateDate 作为刷新截止时间。ISO 时间戳按时区比较，无时区按本机时间，只有日期时包含当地当天。文件缺失、损坏、日期无法解析或任一日期已过均退出 2，保留上次回执且不启动 Editor。该检查不能验证 Unity 签名或账号权益。
- 本机为 Hub 4.0.4。若旧环境使用 3.1.1 或 3.3.1，并已确认遇到特定版本的许可管理故障，优先升级到受支持版本。仅在兼容性排查中可考虑回退到此前验证可用的 2.5.8，或改用 3.7.0（相对前述两版为升级）。未找到官方资料确认这两组版本存在通用故障或保证能修复，不建议在本机直接降级。参见 [Unity 旧版 Hub 兼容性说明](https://docs.unity.com/en-us/hub/install-legacy-hub)。
- 从仓库根目录执行 `python3 -B engine_test/unity/test_cache.py` 可以在临时目录验证拦截、时区及 198 诊断，测试不启动 Unity。

### 验收状态

以[兼容性表](../../reports/v7/engine_drive.md)和本次实测回执为准。上次 Editor 因许可未完成导入，simulation.json 只记录 Blender 模拟。通过自检后，旧 results.json 会在启动 Editor 前移到 Logs/previous-results.json。

## 非默认安装路径与其他平台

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
