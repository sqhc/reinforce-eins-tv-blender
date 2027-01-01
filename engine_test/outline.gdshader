shader_type spatial;
render_mode unshaded, cull_front, world_vertex_coords, shadows_disabled;

uniform float width_m : hint_range(0.0, 0.006, 0.0001) = 0.0024;
uniform vec3 ink_linear = vec3(0.012, 0.010, 0.025);

void vertex() {
    // World-space displacement after skinning. One world unit is one metre.
    VERTEX += normalize(NORMAL) * width_m;
}

void fragment() {
    ALBEDO = ink_linear;
}
