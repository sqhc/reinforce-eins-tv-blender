# v7 外部引擎的 Open 驱动

对外只暴露一个标量 `w = clamp(open, 0, 1)`。把它写给 GEO-Mouth 的 `open`，并用同一个值在骨骼蒙皮**之前**移动 GEO-Head 口周顶点。保留动作中已有的下颌姿态，映射为 **Δjaw(w) = 0°，jaw 最终角度 = 当前动作角度**。不要把骨骼的当前旋转清零。

## 为什么需要补偿

Blender 中的嘴线形态键只移动 GEO-Mouth，最大位移为 3.40 mm。GEO-Head 没有形态键。它的两个局部位移修改器读取嘴线 open，并沿头部局部 Z 改变唇形。导出后，原有的骨骼蒙皮和嘴线目标都在，两个修改器没有在引擎中执行。

使用顶点位移，公式为 `Δ上方向(mm) = w × (3.8 × Open upper 权重 − 3.4 × Open lower 权重)`。以未变形的绑定坐标为起点，每帧重新计算。硬件或 CPU 顶点缓冲均可。不要直接在已蒙皮的世界坐标上叠加。这样不需要第 8 个 morph 对象，也不会把下颌动画重复施加一次。示例只处理 open，其他形态键取零。

[坐标与位移表](lip_profile.csv)包含 266 个非零位置，单位为米，列为 Blender 绑定空间的 `(X, Z, −Y, ΔZ)`。前三列已经转成 glTF 的 Y 向上坐标。最后一列是 w=1 的有符号位移。对每个导入顶点，在相同坐标系中用半径 0.00001 m 查找唯一的行，未命中取 0，全部 266 行必须至少命中一次。材质边界处的重复点都要应用。GLB 重导入头部共 1,303 点，实际命中 342 点。FBX 为 1,223 点，命中 266 点。不能直接使用 Blender 顶点序号。

## 两种格式的无修改器验证（Blender 模拟）

[脚本](../../work/engine_v7.py)先测量 Blender 源场景 Idle 第 1 帧，再在两个空场景分别导入原始 GLB 和 FBX。引擎计算只读绑定坐标、嘴线目标差、骨骼枢轴与权重。对每个点先施加目标差，再以 jaw 权重混合绕枢轴旋转后的点和原点。未调用导入对象的求值网格或修改器。对照组不读位移表进行变形，补偿组另用上面的 CSV。两次导入均为 175 网格、89 骨、5 Action、7 morph 对象。

每格依次为**中央唇距 / 正面中央可见开口**，单位 mm。前者是上下唇环中央点的高度差。后者是中央列首个命中内壁且未被嘴线遮住的射线数乘 0.25 mm。整个窗口 161 × 63，测量条件与 v7 一致。

| 格式 | w | Blender | 仅 morph | morph + 拟合 jaw | morph + 顶点补偿 | 补偿后正面内壁采样 |
|---|---:|---:|---:|---:|---:|---:|
| GLB | 0.5 | 5.56 / 3.00 | 1.96 / 1.00 | 5.59 / 5.00 | 5.56 / 3.00 | 588 |
| GLB | 1 | 9.16 / 6.75 | 1.96 / 1.75 | 9.16 / 8.25 | 9.16 / 6.75 | 1,489 |
| FBX | 0.5 | 5.56 / 3.00 | 1.96 / 1.00 | 5.59 / 5.00 | 5.56 / 3.00 | 588 |
| FBX | 1 | 9.16 / 6.75 | 1.96 / 1.75 | 9.16 / 8.25 | 9.16 / 6.75 | 1,489 |

- **仅骨骼近似的限制**。为拟合满开唇距，沿 Blender 绑定空间 +X 轴绕 jaw 根部 (0,0,1.5) m 增加 `9.8052° × w`（GLB）或 `9.8051° × w`（FBX）。半开约 4.903°。上、下唇中心的 jaw 权重为 0.21、0.85，旋转把两唇和嘴线一起带低。满开时两唇中心各比目标低约 6.17 mm。半开、满开可见高度分别多 2.00、1.50 mm，超过 0.5 mm，不能只按唇距验收。
- **引擎补偿参数**。撤掉以上拟合角，附加角回到 0°，应用位移表。半开时上唇中央 +1.90 mm、下唇 −1.70 mm，满开时 +3.80、−3.40 mm。0、0.25、0.5、0.75、1 五档中，两格式最大唇距绝对误差小于 0.001 mm，可见高度差均为 0 个采样格，全部头部顶点的最大位置误差小于 0.001 mm。[完整数据](engine_drive.json)包括原文件 SHA-256、角度、各档误差与射线数。该结果验证静态几何和投影，不保证不同渲染器的法线、阴影或像素一致。

## 按名寻址

直接解析 GLB 的 JSON 块。由 `nodes[].mesh` 定位 `meshes[index].extras.targetNames`，按大小写取名，再使用相同下标的 `primitives[].targets`。七个节点共 12 个目标，逐个 primitive 已核对数量，两个格式重导入后均与源键名及顺序相同。

| 节点 | mesh 索引 | targetNames，按 0 起算 |
|---|---|---|
| GEO-Mouth | 84 | smile、open |
| GEO-BlinkLid_L / R | 11、12 | blink |
| GEO-Eyelid_Dn_L / R | 36、37 | squint、wide_open |
| GEO-Eyelid_Up_L / R | 38、39 | squint、wide_open |

当前嘴线 open 的下标是 1。`extras.targetNames` 是[导入器约定](https://github.com/KhronosGroup/glTF/issues/2585)。若第三方导入器丢弃名称，可从原 GLB 的上述路径读表并核对顺序，不能假定任一导入器都保留名称。FBX 走自身的 blend shape 通道。

## Godot 4 示例

使用未压缩的 GLB 头部 ArrayMesh，绑定空间与表一致。将 CSV 作为原文件保留在 `res://lip_profile.csv`，关闭顶点压缩与自动生成的独立阴影网格。给已有节点挂脚本并指定两个 MeshInstance3D。每个角色使用自己的运行时头部缓冲。示例展示半开 1 秒后全开，不编辑场景资产。接口见 [MeshInstance3D](https://docs.godotengine.org/en/stable/classes/class_meshinstance3d.html)、[ArrayMesh 顶点更新](https://docs.godotengine.org/en/stable/classes/class_arraymesh.html#class-arraymesh-method-surface-update-vertex-region) 和 [Mesh 格式](https://docs.godotengine.org/en/stable/classes/class_mesh.html)。

```gdscript
extends Node
@export var head: MeshInstance3D
@export var mouth: MeshInstance3D
var mesh: ArrayMesh
var base := []
var delta := []
var index: int

func _ready():
    index = mouth.find_blend_shape_by_name("open")
    assert(index >= 0)
    var file := FileAccess.open("res://lip_profile.csv", FileAccess.READ)
    file.get_csv_line()
    var rows := []
    while not file.eof_reached():
        var c := file.get_csv_line()
        if c.size() == 4:
            rows.append([Vector3(float(c[0]), float(c[1]), float(c[2])), float(c[3])])
    var used := {}
    mesh = head.mesh.duplicate() as ArrayMesh
    head.mesh = mesh
    for s in range(mesh.get_surface_count()):
        var fmt: int = mesh.surface_get_format(s)
        assert((fmt & Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES) == 0)
        var v: PackedVector3Array = mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]
        var dz := PackedFloat32Array()
        dz.resize(v.size())
        for i in range(v.size()):
            for k in range(rows.size()):
                if v[i].distance_to(rows[k][0]) <= 0.00001:
                    dz[i] = rows[k][1]
                    used[k] = true
                    break
        base.append(v)
        delta.append(dz)
    if used.size() != 266:
        push_error("Check CSV, axes, scale and compression")
        return
    drive(0.5)
    await get_tree().create_timer(1.0).timeout
    drive(1.0)

func drive(value: float):
    var w := clampf(value, 0.0, 1.0)
    mouth.set_blend_shape_value(index, w)
    for s in range(base.size()):
        var v: PackedVector3Array = base[s].duplicate()
        for i in range(v.size()):
            v[i] += Vector3.UP * delta[s][i] * w
        mesh.surface_update_vertex_region(s, 0, v.to_byte_array())
```

## Unity 示例

保存为 `LipOpen.cs`，挂到已有节点，指定两个 SkinnedMeshRenderer 和 CSV TextAsset。启用头部网格 Read/Write，关闭网格压缩。示例默认导入转换为 X 镜像，模型朝 +Z，单位米。若导入器翻转 Z 而非 X，改 `axis` 为 (1,1,−1)。若 FBX 轴交换、单位或偏移保存在父节点，需先将头部绑定坐标转换为表坐标，并用逆变换将位移向量转回头部空间。不要用动画后的世界坐标查表。本 FBX 使用 0–100，先校验导入的[目标帧满权重](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/Mesh.GetBlendShapeFrameWeight.html)，由 [SetBlendShapeWeight](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/SkinnedMeshRenderer.SetBlendShapeWeight.html) 写入。

```csharp
using UnityEngine;
using System.Collections;
using System.Globalization;
using System;

public class LipOpen : MonoBehaviour {
    public SkinnedMeshRenderer head, mouth;
    public TextAsset profile;
    public Vector3 axis = new Vector3(-1, 1, 1);
    Mesh original, runtime;
    Vector3[] basis, current;
    float[] dz;
    int index;
    float full;

    IEnumerator Start() {
        Mesh m = mouth.sharedMesh;
        index = m.GetBlendShapeIndex("open");
        if (index < 0) throw new Exception("Missing open");
        full = m.GetBlendShapeFrameWeight(index, m.GetBlendShapeFrameCount(index)-1);
        original = head.sharedMesh;
        basis = original.vertices;
        current = new Vector3[basis.Length];
        dz = new float[basis.Length];
        int matched = 0;
        foreach (string row in profile.text.Trim().Split('\n')) {
            if (row.StartsWith("x_m,")) continue;
            var r = Array.ConvertAll(row.Split(','), s => float.Parse(s, CultureInfo.InvariantCulture));
            Vector3 p = Vector3.Scale(new Vector3(r[0],r[1],r[2]), axis);
            bool found = false;
            for (int i=0; i<basis.Length; ++i) {
                if ((basis[i]-p).sqrMagnitude > 1e-10f) continue;
                dz[i] = axis.y * r[3];
                found = true;
            }
            if (found) ++matched;
        }
        if (matched != 266) throw new Exception("Check CSV, axes, scale and compression");
        runtime = Instantiate(original);
        head.sharedMesh = runtime;
        Drive(0.5f);
        yield return new WaitForSeconds(1f);
        Drive(1f);
    }

    public void Drive(float value) {
        if (Mathf.Abs(full - 100f) > 0.001f) throw new Exception("Expected full frame at 100");
        float pct = Mathf.Clamp(value * 100f, 0f, 100f);
        mouth.SetBlendShapeWeight(index, pct);
        float w = mouth.GetBlendShapeWeight(index) / 100f;
        for (int i=0; i<basis.Length; ++i)
            current[i] = basis[i] + Vector3.up * (w*dz[i]);
        runtime.vertices = current;
    }

    void OnDestroy() {
        if (runtime == null) return;
        if (head && head.sharedMesh == runtime) head.sharedMesh = original;
        Destroy(runtime);
    }
}
```

两个示例只复制实例的运行时顶点数据，不创建角色节点、骨骼或形态键。若动画控制器每帧回写嘴线权重，在动画求值后调用驱动。示例用于比较顶点位置，沿用原法线。Unity 示例已用本机 6000.3.11f1 程序集编译通过，本机没有可用的 Unity 编辑器许可证，未在 Unity 中运行。

## 真实引擎实测

已在 Godot 4.5.1 官方版的 Metal 图形设备上运行 [GLB 工程](../../engine_test/README.md)。分别对 [1311119 基线](../../engine_test/baseline.json)和[下颌修正后的 GLB](../../engine_test/results.json)实测，结果一致。运行时读取 jaw 局部四元数和嘴线权重，使用引擎求值后的顶点测距、投射正交射线，没有调用 Blender。

| open | 实测中央唇距 mm | 实测可见开口 mm | 相对 Blender 参考值的绝对误差 mm | 内壁采样 |
|---|---:|---:|---|---:|
| 0.5 | 5.559921 | 3.00 | 0.000079 / 0 | 588 |
| 1 | 9.159923 | 6.75 | 0.000077 / 0 | 1,489 |

两档实测回读的 open 分别为 0.5、1，均无需乘 100。保持原 jaw 姿态，附加角 0°。不补偿时，嘴线移动但唇距均保持在 1.95992 mm，正面可见高度分别只有 1.00、1.75 mm。原因是 GEO-Head 没有接收 Blender 位移修改器的输出。在蒙皮前同步原 CSV 的 266 行位移，命中 342 个导入顶点，误差恢复至 0.5 mm 内。没有重新标定位移表。

本节验证了 Godot 加载 GLB 的两档静态 open。上文 FBX、0.25 和 0.75 两档、拟合下颌角等结果来自 Blender 内模拟。Unity 尚无实测结果。

## 引擎版本兼容性

| 版本与输入 | 状态 | 半开唇距 / 可见开口 mm | 全开唇距 / 可见开口 mm |
|---|---|---|---|
| Godot 4.5.1，GLB，Metal | [真实运行](../../engine_test/results.json) | 5.559921 / 3.00 | 9.159923 / 6.75 |
| Godot 4.6.3，GLB，Vulkan | [真实运行](../../engine_test/results_46.json) | 5.559921 / 3.00 | 9.159923 / 6.75 |
| Unity 6000.3.11f1，FBX | [实测待补](../../engine_test/unity/README.md)，Hub 未登录，Editor 198，CLI 127，账号输入未配置 | 无 | 无 |
| Blender 5.2.2 模拟 Unity 的 FBX 权重与顺序 | [仅模拟](../../engine_test/unity/simulation.json) | 5.55992 / 3.00 | 9.15992 / 6.75 |

两个 Godot 版本使用同一 GLB、test.gd 和补偿表，包含关闭补偿的对照组。open 按名索引 1，半开和全开均相差 0 mm，未改映射或求值顺序。4.6.3 的 Metal 路径在结果写出后的退出阶段发生过着色器缓存释放崩溃，表内选取正常退出的 Vulkan 运行。复现方法见[测试工程](../../engine_test/README.md)。

Unity 工程对输入先乘 100 再显式钳制，读回后除以 100，同步唇缘位移。旧工程可能启用自动钳制，现代版本关闭旧版兼容开关时可以写入范围外数值，详见 [Unity 官方兼容开关说明](https://docs.unity3d.com/kr/6000.0/ScriptReference/PlayerSettings-legacyClampBlendShapeWeights.html)。驱动规则与[引擎侧材质重建](engine_style.md)相互独立。


本轮再次执行 Unity 许可检查，详情见[逐步命令、退出码与激活方法](../../engine_test/unity/README.md)。FBX 导入脚本已显式打开 importBlendShapes 与 importBlendShapeDeformPercent，重新导入后检查两者并回写实测回执。脚本编译成功，运行时读回仍待许可。0.5 和 1 分别显式映射到 50 和 100。重新运行 Blender 降级模拟，结果与表中相同。

原 Godot 4.5.1 / 4.6.3 的嘴部验证脚本与 GLB 未改动。本轮另用 4.6.3 的 [Next Pass 场景](../../engine_test/outline.tscn)复用相同驱动，在 Idle 第 1 帧回读 open=1。该场景只做外观检查，不替代上表中的唇距测量。
