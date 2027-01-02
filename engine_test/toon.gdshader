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
