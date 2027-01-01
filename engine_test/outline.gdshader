shader_type spatial;
render_mode unshaded, cull_front, world_vertex_coords, shadows_disabled;

uniform float base_width : hint_range(0.0, 0.006, 0.0001) = 0.0024;
uniform vec3 ink_linear = vec3(0.012, 0.010, 0.025);

void vertex() {
    // World-space displacement after skinning. One world unit is one metre.
    // COLOR_0.r is the linear outline-group weight. Solidify retains 35% at zero.
    NORMAL = normalize(NORMAL);
    COLOR.r = mix(0.35, 1.0, clamp(COLOR.r, 0.0, 1.0));
    VERTEX += NORMAL * base_width * COLOR.r;
}

void fragment() {
    ALBEDO = ink_linear;
}
