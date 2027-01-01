# v7 引擎侧三阶赛璐璐重建

![左侧 Blender EEVEE，右侧 Godot 4.6.3](../../engine_test/open_comparison.png)

左侧为原 [Blender Open](../../render/v7/open_close.png)，右侧为 [Godot 4.6.3 引擎截图](../../engine_test/godot_open.png)。两边都在画面右上方受光，左脸和下巴进入偏冷的紫色阴影。Godot 的右颊亮阶较窄，部分刘海内线和下巴轮廓没有复现。对照图只加标题和边距，两张原图均保留 1440 × 1240 像素。

## 实际导出信息

[只读检查脚本](../../work/engine_style_v7.py)直接解析 GLB 的 JSON 块与 FBX 的 Material 数据，读取原场景的灯光和色带。完整的 23 组参数、材质名、贴图和文件摘要见[原始回执](engine_style.json)。

| 属性 | GLB | FBX |
|---|---|---|
| 材质 | 23 个 metallic-roughness PBR 材质 | 23 个 Phong 材质 |
| 基础色 | baseColorFactor，未写时按白色处理 | DiffuseColor |
| 贴图 | ClosedLash、Mantle、Bolero、Peplum 的基础色贴图 | 4 个基础色纹理连接 |
| 无光照 | 未声明 KHR_materials_unlit，存在 specular、sheen 扩展 | Phong，23 个 EmissiveFactor 均为 0，未携带 Blender 三阶逻辑 |
| 描边 | 无 TV Ink 槽和渲染外壳 | 无 TV Ink 槽和渲染外壳 |

例子取线性 RGB。M_Skin 的基础色约为 (1.0000, 0.7913, 0.6795)，M_Hair 为 (0.7605, 0.7758, 0.9216)，M_Mouth 为 (0.2159, 0.0437, 0.0648)。**源工程的描边仅 Blender 内生效，引擎侧需要第二材质槽或 shader outline pass**。上图保留只验证色阶的原始对照，本文末尾另列 Godot Next Pass 的独立实测。

## Blender 基准

| 参数 | 实测 |
|---|---|
| 显示与采样 | EEVEE，Standard，64 采样，Filter 2.00 px |
| 色带 | 23 个 Constant 三阶，阈值 0.36 / 0.72 |
| Softness | TV Edge 组总宽度 0.02，阈值两侧各 0.01，二次过渡 |
| M_Skin、M_ClosedLash | 阴影 (0.74, 0.66, 0.88)，中间 (0.94, 0.89, 0.98) |
| 其余 21 个材质 | 阴影 (0.34, 0.36, 0.48)，中间 (0.67, 0.70, 0.81) |
| 亮阶 | 全部为 (1, 1, 1) |
| 单一主光 | LGT_Key，白色 Sun，能量 9.5 |
| 外壳厚度 | 头 2.4、发 2.2、外套 3.2、裙 2.8、翼 2.5 mm，保持原表 |

表中的色阶是基础色的线性乘数。Blender 从表面指向 Sun 的归一化方向为 (0.400669, −0.756820, 0.516418)，来自光对象局部 +Z。光线传播方向与它相反。换到本 GLB 的 (X, Z, −Y) 空间，朝向光源的向量是 **(0.400669, 0.516418, 0.756820)**。不要在点积中再取反。

## Godot 4 的最小 ShaderMaterial

以下是 [4.6.3 实际运行的着色器](../../engine_test/toon.gdshader)。本次主动使用 unshaded 模式，以单一世界空间光向量自行计算明暗，避免默认 PBR 再照明。原始 GLB 并未声明 unlit。法线从片元视空间转到世界空间，基础色和纹理使用 source_color，三阶乘数保持线性。参见 [Godot 空间着色器](https://docs.godotengine.org/en/4.6/tutorials/shaders/shader_reference/spatial_shader.html) 和 [着色器语言](https://docs.godotengine.org/en/4.6/tutorials/shaders/shader_reference/shading_language.html)。

```glsl
shader_type spatial;
render_mode unshaded, cull_back;

uniform vec4 base_color : source_color = vec4(1.0);
uniform sampler2D base_map : source_color, hint_default_white;
uniform vec3 toward_sun = vec3(0.400669, 0.516418, 0.756820);
uniform vec3 shadow = vec3(0.74, 0.66, 0.88);
uniform vec3 midtone = vec3(0.94, 0.89, 0.98);
uniform float width : hint_range(0.0, 0.1) = 0.02;

float band(float lightness, float edge) {
    float x = lightness - edge;
    float a = clamp(1.0 - 2.0 * abs(x) / max(width, 1e-7), 0.0, 1.0);
    return mix(step(0.0, x), 0.5, a * a);
}

void fragment() {
    vec3 normal_world = normalize(mat3(INV_VIEW_MATRIX) * NORMAL);
    float n = max(0.0, dot(normal_world, normalize(toward_sun)));
    vec3 tint = mix(shadow, midtone, band(n, 0.36));
    tint = mix(tint, vec3(1.0), band(n, 0.72));
    ALBEDO = base_color.rgb * texture(base_map, UV).rgb * tint;
}
```

将上面的代码保存为 res://toon.gdshader。以已经加载的 MeshInstance3D 和一个表面索引为输入，按原材质名选择色调。完整绑定和视口采集见 [style.gd](../../engine_test/style.gd)。

```gdscript
func apply_band(node: MeshInstance3D, surface: int):
    var src: StandardMaterial3D = node.mesh.surface_get_material(surface)
    var mat := ShaderMaterial.new()
    mat.shader = load("res://toon.gdshader")
    mat.set_shader_parameter("base_color", src.albedo_color)
    if src.albedo_texture:
        mat.set_shader_parameter("base_map", src.albedo_texture)
    if src.resource_name not in ["M_Skin", "M_ClosedLash"]:
        mat.set_shader_parameter("shadow", Vector3(0.34, 0.36, 0.48))
        mat.set_shader_parameter("midtone", Vector3(0.67, 0.70, 0.81))
    node.set_surface_override_material(surface, mat)
```

这个简化模型用 max(0, N·L) 近似 Shader to RGB 输入，没有模拟 Blender 的能量响应、投影遮挡和渲染外壳。切勿直接将点积乘以 9.5，那会把大部分区间推入亮阶。

## 截图验收

Godot 4.6.3、Vulkan Forward Mobile、4× MSAA，应用原 open=1 补偿，保持原 jaw。相机保持水平视场宽度，按 36 mm 传感器和 96 mm 镜头换算。坐标从图像左上角开始。下表为 [8 位截图采样](../../engine_test/style_samples.json)，与前面的线性 RGB 分开使用。

| 像素 | Blender | Godot | 观察 |
|---|---|---|---|
| (270, 590) | 223, 191, 203 | 223, 191, 203 | 左侧阴影，蓝分量高于绿分量 |
| (802, 517) | 255, 230, 215 | 255, 230, 215 | 右上方亮面 |
| (1160, 590) | 255, 230, 215 | 248, 218, 213 | 右颊在 Godot 落入中间阶，仍比左侧明亮 |

光照方向和阴影偏色通过，未要求像素一致。原 Blender 转台按相同相机路径重渲染 30 帧，解码 RGB24 的 SHA-256 与[上轮记录](render_regression.json)一致。复跑命令见[测试工程](../../engine_test/README.md)。

## Unity URP 思路，未实测

使用线性工作空间。URP 自定义前向 pass 引用 Lighting.hlsl，通过 GetMainLight() 获取主光及朝向光源的方向。将 FBX 导入后的世界法线归一化，再与该方向点积。按相同两道阈值、二次过渡和线性乘数组合采样基础色。结果直接输出，避免叠加第二遍 Lit 漫反射。若开启主光阴影，可单独标定 shadowAttenuation 对分阶输入的影响。按导入器实际轴向换算灯光，用右上方受光检查符号。描边需要独立反面剔除策略的额外绘制，未在本轮实现。参见 [Unity URP 主光接口](https://docs.unity3d.com/cn/6000.0/Manual/urp/use-built-in-shader-methods-lighting.html)。

## 引擎与 Blender 已知差异

### 右颊色阶

上面的原始 Open 近景取 Blender Idle 第 1 帧，Godot 使用 GLB 绑定姿态，未播放动画。两边均为 open=1、正面方位角 0°，镜头略向上约 0.74°，96 mm 焦距，1440 × 1240。画面右颊的 M_Skin 在 (1160, 590) 处由 Blender 亮阶 (255, 230, 215) 落到 Godot 中间阶 (248, 218, 213)。此坐标仅适用于原始近景，不适用于下方范围更大的头部图。

Blender 用 Shader to RGB 求光照后分阶，Godot 直接对世界法线与主光方向的点积分阶。两条管线对亮阶起点的判断有差异，但方向和冷暖关系一致。保留两边的 0.36 / 0.72 与 0.02。本轮没有重新标定阈值。

### 材质语义

GLB 携带 23 个 PBR 材质，未声明 KHR_materials_unlit。Godot 4.6.3 导入后实际读到 23 个 StandardMaterial3D，再用 ShaderMaterial 覆盖。Unity 端按常规 glTF PBR 映射导入时应得到 PBR 材质，具体 Shader 取决于导入器和渲染管线。当前 Unity 最小工程走 FBX，采用 ImportStandard。原 FBX 记录为 Phong，Unity 编辑器受许可限制，尚未实测导入结果。

希望得到平涂效果时，需要在引擎内替换成 Unlit 或 Toon 材质。GLB 本身不包含 Blender 的灯光分阶、描边和修改器逻辑。

### Godot 4.6.3 反向外壳实测

**头部，正面，Idle 第 1 帧，open=1。** [Blender 原图](../../engine_test/outline/blender_head.png) · [Godot 原图](../../engine_test/outline/godot_head.png)

![头部反向外壳对照](../../engine_test/outline/head_comparison.png)

**外套，略偏侧面，Idle 第 1 帧，open=1。** [Blender 原图](../../engine_test/outline/blender_coat.png) · [Godot 原图](../../engine_test/outline/godot_coat.png)

![衣摆反向外壳对照](../../engine_test/outline/coat_comparison.png)

[参考相机脚本](../../work/outline_reference_v7.py)在内存中求值，不保存 .blend。[Godot 测试场景](../../engine_test/outline.tscn)读取[同一组相机位置、目标点和水平视场](../../engine_test/outline/cameras.json)，定位到烘焙 Idle 的 0 秒并暂停，然后复用原有嘴部驱动。Godot 4.6.3 stable 在 Apple M3 Max、Vulkan Forward Mobile、4× MSAA 下运行。图片不做缩放或修图。

反向外壳不会随 GLB / FBX 导出。[Godot 脚本](../../engine_test/outline.gd)按对象名读取 Blender 的 [Solidify 厚度表](style.json)，将 [outline.gdshader](../../engine_test/outline.gdshader) 作为独立 ShaderMaterial 挂到 Toon 材质的 next_pass。主材质缓存以原材质名和宽度共同区分，防止相同颜色的非描边对象继承外壳。运行时只重绘原有表面，不创建模型网格。参见 [Godot Material.next_pass](https://docs.godotengine.org/en/4.6/classes/class_material.html) 和 [Spatial Shader 坐标约定](https://docs.godotengine.org/en/4.6/tutorials/shaders/shader_reference/spatial_shader.html)。

| 对象范围 | 数量 | 世界空间外推宽度 |
|---|---:|---:|
| GEO-Head | 1 | 0.0024 m |
| GEO-Hair_*，含发帽、刘海、侧发、后发和发饰 | 23 | 0.0022 m |
| GEO-Coat_Back_L/R、GEO-Coat_Side_L/R | 4 | 0.0032 m |
| GEO-Dress_Skirt | 1 | 0.0028 m |
| GEO-Wing_*，含羽片和底膜 | 74 | 0.0025 m |

Godot 侧描边仅覆盖表中 103 个对象的 157 个材质表面。其余 72 个网格沿用原本无外壳的设置，未给眼部、嘴线或装饰件统一描边。完整对象名、宽度和每个对象的接缝数据见[运行时回执](../../engine_test/outline/audit.json)。

- **缩放和方向。** 挂载前检查 175 个 MeshInstance3D，世界缩放均为 (1,1,1)，无需 Apply Scale。使用 world_vertex_coords 和归一化世界法线，按米向外推，剔除正面，保留深度测试。颜色采用 Blender TV Ink 的线性 RGB (0.012, 0.010, 0.025)。没有使用 Grow，也没有改动 GLB 节点变换。
- **硬边与接缝。** 在每个对象内部跨材质表面对绑定坐标完全相同的点检查法线与 UV。共发现 2,016 个重复位置的额外顶点，法线点积低于 0.99999 的有 0 个，UV 不一致的有 0 个。该检查针对重复位置处分裂，不排除任意视角下的遮挡。两张同机位图未发现主轮廓开裂，无需重算法线、单独关闭对象或全局加粗。
- **可见差别。** Blender 在邻近表面按 outline-group 衰减，最低保留 35% 厚度。最小 Godot 方案按对象使用恒定宽度，刘海内部短线、下颌与发帽重合处和衣摆叠层的局部粗细仍有不同。外套金边属于基础材质，不是额外一道描边。只验证这两个机位的主轮廓，不推断整段动作或全部翼尖的所有角度。
- **Unity。** 未重建描边。若需要同类效果，应在 URP 另行实现剔除正面的外壳 pass，并按场景单位与蒙皮后法线验证厚度。
