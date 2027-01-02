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
// Surface to light, world space. Blender Sun local +Z transformed by (x,z,-y).
uniform vec3 toward_sun = vec3(0.400669, 0.516418, 0.756820);
uniform vec3 shadow = vec3(0.74, 0.66, 0.88);
uniform vec3 midtone = vec3(0.94, 0.89, 0.98);
uniform float width : hint_range(0.0, 0.1) = 0.02;

// M_Skin only: 0.63 在近景中更接近 Blender 参考图，但会影响整块皮肤，默认保持 0.72。
uniform float light_edge = 0.72;
uniform bool classify = false;

float band(float lightness, float edge) {
    float x = lightness - edge;
    float a = clamp(1.0 - 2.0 * abs(x) / max(width, 1e-7), 0.0, 1.0);
    return mix(step(0.0, x), 0.5, a * a);
}

void fragment() {
    vec3 normal_world = normalize(mat3(INV_VIEW_MATRIX) * NORMAL);
    float n = max(0.0, dot(normal_world, normalize(toward_sun)));
    vec3 tint = mix(shadow, midtone, band(n, 0.36));
    tint = mix(tint, vec3(1.0), band(n, light_edge));
    ALBEDO = base_color.rgb * texture(base_map, UV).rgb * tint;
    if (classify) {
        ALBEDO = n < 0.36 ? vec3(1.,0.,0.) : (n < light_edge ? vec3(0.,1.,0.) : vec3(0.,0.,1.));
    }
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

Blender 用 Shader to RGB 求光照后分阶，Godot 直接对世界法线与主光方向的点积分阶。两条管线对亮阶起点的判断有差异，但方向和冷暖关系一致。保留两边的 0.36 / 0.72 与 0.02。下文另列 Godot 皮肤材质的阈值试验。

### 材质语义

GLB 携带 23 个 PBR 材质，未声明 KHR_materials_unlit。Godot 4.6.3 导入后实际读到 23 个 StandardMaterial3D，再用 ShaderMaterial 覆盖。Unity 端按常规 glTF PBR 映射导入时应得到 PBR 材质，具体 Shader 取决于导入器和渲染管线。当前 Unity 最小工程走 FBX，采用 ImportStandard。原 FBX 记录为 Phong，Unity 编辑器受许可限制，尚未实测导入结果。

希望得到平涂效果时，需要在引擎内替换成 Unlit 或 Toon 材质。GLB 本身不包含 Blender 的灯光分阶、描边和修改器逻辑。

### bb177b1 固定宽度参考

**头部，正面，Idle 第 1 帧，open=1。** [Blender 原图](../../engine_test/outline/blender_head.png) · [Godot 原图](../../engine_test/outline/godot_head.png)

![头部反向外壳对照](../../engine_test/outline/head_comparison.png)

**外套，略偏侧面，Idle 第 1 帧，open=1。** [Blender 原图](../../engine_test/outline/blender_coat.png) · [Godot 原图](../../engine_test/outline/godot_coat.png)

![衣摆反向外壳对照](../../engine_test/outline/coat_comparison.png)

[参考相机脚本](../../work/outline_reference_v7.py)在内存中求值，不保存 .blend。[Godot 测试场景](../../engine_test/outline.tscn)读取[同一组相机位置、目标点和水平视场](../../engine_test/outline/cameras.json)，定位到烘焙 Idle 的 0 秒并暂停，然后复用原有嘴部驱动。Godot 4.6.3 stable 在 Apple M3 Max、Vulkan Forward Mobile、4× MSAA 下运行。图片不做缩放或修图。

反向外壳不会随 GLB / FBX 导出。[Godot 脚本](../../engine_test/outline.gd)按对象名读取 Blender 的 [Solidify 厚度表](style.json)，在固定宽度对照中将 [outline_fixed.gdshader](../../engine_test/outline_fixed.gdshader) 作为独立 ShaderMaterial 挂到 Toon 材质的 next_pass。主材质缓存以原材质名和宽度共同区分，防止相同颜色的非描边对象继承外壳。运行时只重绘原有表面，不创建模型网格。参见 [Godot Material.next_pass](https://docs.godotengine.org/en/4.6/classes/class_material.html) 和 [Spatial Shader 坐标约定](https://docs.godotengine.org/en/4.6/tutorials/shaders/shader_reference/spatial_shader.html)。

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

### 描边差异与局部衰减

![同机位头部，左为 bb177b1，右为顶点变宽](../../engine_test/outline_v2/head_comparison.png)

![同机位外套，左为 bb177b1，右为顶点变宽](../../engine_test/outline_v2/coat_comparison.png)

![后发与外套，本次补拍的固定宽度与变宽对照](../../engine_test/outline_v2/rear_comparison.png)

**变宽覆盖**上表全部 103 个对象，含头、23 个头发对象、4 片外套、短裙和 74 个翼部对象。**固定宽度回退为 0 个**。原来无外壳的 72 个对象仍无外壳。三个机位未见新增主轮廓裂口。发梢之间仍会因前后遮挡出现短线，金边仍来自衣物材质。此结论仅覆盖截图视角。

[导出脚本](../../work/export_outline_v2.py)读取原 outline-group，未入组的点按零权重处理。用 POINT 域的浮点 InkWeight 写入线性 (w, 1, 1, 1)，以 NAME 导出到[独立 GLB](../../engine_test/outline_v2/Reinforce_Eins_TV_outline.glb)。[导出校验](../../engine_test/outline_v2/export_check.json)逐项比较节点、原顶点属性、索引、蒙皮、形态键及动画采样，维持 175 网格、89 骨、5 Action、7 morph 对象。103 个对象的 COLOR_0 为归一化 16 位通道，17,887 条导出顶点记录中 127 条为零，12,636 条小于 1。与原组最大误差低于 0.000008。

[Godot 4.6.3 回执](../../engine_test/outline_v2/audit.json)覆盖 157 个表面，读回 12,636 条衰减记录。各对象红通道最小值与 GLB 的最大差为 0.003861，低于 1/255。2,016 个重复坐标的法线、UV 和权重分裂各为 0。175 个世界缩放均为单位向量。[主着色器](../../engine_test/outline.gdshader)与[独立版本](../../engine_test/outline_v2.gdshader)内容相同。对蒙皮后的世界法线归一化，以米为单位计算厚度，公式为 `base_width × (0.35 + 0.65 × clamp(w, 0, 1))`。零权重保留 35%，满权重沿用原表。Toon 主材质不乘顶点色，防止红通道改变肤色。Unity 未重建描边。

**检查方法**　在同一 GLB 副本上切换 Next Pass，固定宽度的头和外套图均与 bb177b1 的 RGB 完全一致。背面是本次新增的同机位对照。另将底色和背景清为黑、外壳输出白，保留深度测试和 4× MSAA，统计各原图矩形内 R8 ≥ 128 的像素。坐标为左上角 x、y、宽、高。掩码与原图均保存在 [outline_v2](../../engine_test/outline_v2/)。

| 区域 | 矩形 px | 固定 | 变宽 | 描边覆盖减少 |
|---|---|---:|---:|---:|
| 刘海 | 480,300,500,305 | 12,813 | 11,296 | 11.84% |
| 下颌与头发 | 450,800,540,175 | 8,071 | 5,625 | 30.31% |
| 后发发梢与外套，背面 | 680,650,420,300 | 10,612 | 9,347 | 11.92% |
| 短裙与外套 | 440,205,520,186 | 3,824 | 3,783 | 1.07% |
| 衣摆与腿 | 450,391,530,405 | 5,488 | 5,408 | 1.46% |

下颌与后发重叠处的厚线减轻。衣摆与腿附近变化小，未观察到明显少一条线。矩形内可能有多种轮廓，覆盖量能反映局部线条占用面积，不能据此推算消除了几条双线。

### 右颊亮阶与光照方向

![Blender 参考与 Godot 默认、微调及局部匹配试验](../../engine_test/cheek/comparison.png)

[测量脚本](../../engine_test/cheek.gd)沿用最初的正面 Open 近景。基准图与原 Godot RGB 逐像素一致。在画面右侧 M_Skin 上，以原图左上角为原点，取中心 (1080,615)、半径 (127,78) 的椭圆，避开眼睛、头发和嘴。共 31,103 个像素。取 `n = max(0, dot(N_world, normalize(toward_sun)))`，以阈值中心划分，保留实际过渡总宽度 0.02。诊断渲染将暗、中、亮三阶编码为红、绿、蓝，按主通道计数。所有试验的阴影与未归类数均为零。见[数值回执](../../engine_test/cheek/results.json)与[分阶裁片](../../engine_test/cheek/)。

| Godot 中间阶区间 | 中间阶像素 | 占比 | 亮阶像素 | (1160,590) 实际 RGB |
|---|---:|---:|---:|---|
| [0.36, 0.72) 默认 | 23,845 | 76.66% | 7,258 | 248,218,213 |
| [0.36, 0.70) | 18,852 | 60.61% | 12,251 | 248,218,213 |
| [0.36, 0.68) | 14,547 | 46.77% | 16,556 | 248,218,213 |
| [0.36, 0.66) | 10,790 | 34.69% | 20,313 | 253,226,214 |
| [0.36, 0.64) | 7,727 | 24.84% | 23,376 | 255,230,215 |
| [0.36, 0.63) | 6,439 | 20.70% | 24,664 | 255,230,215 |
| [0.36, 0.62) | 5,276 | 16.96% | 25,827 | 255,230,215 |

**建议**　只想小幅扩展亮阶时，在 Godot 的 M_Skin 设置 `mat.set_shader_parameter("light_edge", 0.70)`，中间阶下降 16.05 个百分点。若专门匹配此近景，0.63 在本次候选中最接近参考，原采样点也回到亮阶。Blender 同一区域按成片 sRGB 到中间阶、亮阶两种标色的最近距离估计为 19.45%，与 0.63 的结果差约 1.25 个百分点。该估计包含抗锯齿和渐变，不能等同于 Blender 内部着色器分类。试验会影响整块皮肤材质，其他角度未标定，故不更改默认 0.36 / 0.72 或 Blender 参数。

**方向复核**　从 [Blender 回执](engine_style.json)读取 Sun 的 +Z，换轴后与实际 shader 默认 `toward_sun` 的归一化向量差小于 0.000002。模型中 DirectionalLight3D 数量为 0，场景用 unshaded 和上述向量计算光照，无需新增灯光。亮阶位置的差异来自 Shader to RGB 与法线点积的求值方式。

**Blender 回归**　重新渲染中性转台 30 帧。按帧号拼接的 896 × 720 RGB24 摘要与 bb177b1 [回执](../../engine_test/verification.json)一致，SHA-256 为 `246bf1f7afe026d819e20d3cd22382389b5172a3f0e8ce2a7887eb7b0babdd7d`。原工程、交付目录和描边厚度表未修改。

### 衣摆局部诊断

**结论**　短裙与外套边缘存在两件衣物各自的轮廓。衣摆与腿区域的服装顶点则全部保留原线宽。没有发现权重烘焙异常，也没有证据表明两条线已同时衰减到指定区间但仍然可见。保留现有权重、描边厚度与深度设置。

[Godot 4.6.3 诊断场景](../../engine_test/hem.tscn)复用上面的 coat 机位、Idle 0 秒、open=1、Vulkan Mobile 与 4× MSAA。进入诊断前的 RGB 与 [6ebf7f2 的变宽图](../../engine_test/outline_v2/godot_coat.png)逐像素一致。在仓库根目录复测，结果写入[分层掩码目录](../../engine_test/outline_v2/hem/)和[逐对象回执](../../engine_test/outline_v2/hem/diagnostic.json)。

```sh
godot --path engine_test --audio-driver Dummy --rendering-driver vulkan --rendering-method mobile --max-fps 30 --quit-after 600 res://hem.tscn
```

**第一步，核对顶点。** 按蒙皮后坐标投影，取前表相同的两个矩形，统计 5 件衣物的表面顶点记录。保留材质边界的重复顶点及被遮挡点。R 是进入 shader 前的 COLOR_0.r，实际宽度比例为 `0.35 + 0.65 × R`。因此 R 在 0.35–0.50 时，线宽为原厚度的 57.75%–67.50%。

| 区域 | 记录数 | R=0 | 0<R<0.35 | 0.35≤R≤0.50 | 0.50<R<1 | R=1 |
|---|---:|---:|---:|---:|---:|---:|
| 短裙与外套 | 667 | 0 | 70 | 12 | 42 | 543 |
| 衣摆与腿 | 212 | 0 | 0 | 0 | 0 | 212 |

第二行含左、右后摆 95、105 条和左、右侧摆各 6 条。短裙在此矩形没有顶点，但三角面延伸至窗口内。五件衣物的完整网格均包含非满权重，最小值与[导出记录](../../engine_test/outline_v2/export_check.json)之差均小于 1/255，满权重数量逐件一致。[原始分组脚本](../../work/style_v61.py)按静置表面间距在 9 mm 内衰减，外套邻近判断不包括腿部，且不随动作重算。下部集中为 1 与该规则相符。无需修复烘焙。

**第二步，核对实际可见的线。** [诊断脚本](../../engine_test/hem.gd)保留所有表面的遮挡，依次点亮一件衣物的外壳。掩码红通道为该件的可见轮廓，绿色标记插值后的原始红通道 R 落在 0.35–0.50 的片元，蓝色标记 R ≥ 0.99999。各通道以 128 为覆盖门槛。下表按对象累加，边缘像素可能有多件贡献，范围仅限 5 件衣物，与上方全场景黑白掩码的统计口径不同。

| 区域 | 服装描边像素记录 | R 在 0.35–0.50 | 接近满权重 | 满权重占比 |
|---|---:|---:|---:|---:|
| 短裙与外套 | 3,649 | 101 | 2,574 | 70.54% |
| 衣摆与腿 | 1,655 | 0 | 1,655 | 100% |

**第三步，分辨两条相邻轮廓。** 沿水平扫描线找两段相邻、来自不同衣物的轮廓，最近边缘相距 3–12 px，中间有 2–11 px 不属于这五件衣物的描边。排除同像素归属不明的端点。短裙与右侧摆有 16 处行采样，例如 y=379 的 x=521、525。短裙与左侧摆有 49 处，例如 y=362 的 x=873、879。65 处均为两个满权重端点。这是相邻线的横截面数量，同一条轮廓可跨多行。衣摆与腿窗口在此判据下为 0，腿自身未挂外壳。此检查不覆盖任意方向或全部姿态。

按对象独立绘制 inverted hull 可以让两个表面各自成线，变宽只控制厚度，不能保证合并相邻轮廓。当前样本无法证明进一步衰减也无效。若后续要抑制内部线，可先试按深度筛选轮廓或局部深度偏移，检查遮挡和断线后再决定。单纯多画一层外壳没有消线保证。

### 近景皮肤预设

[toon.gdshader](../../engine_test/toon.gdshader) 的 `light_edge` 已是独立 uniform。仅在 M_Skin 材质实例上调用 `mat.set_shader_parameter("light_edge", 0.63)`，恢复时传入 0.72。0.63 在近景中更接近 Blender 参考图，但会影响整块皮肤，默认保持 0.72。该参数只控制亮阶，描边 shader 和 Blender 阈值不受影响。
