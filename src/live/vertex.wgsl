// Camera block. All matrices have depth in [0,1], y up, Z is world up.
struct Scene {
    vp: mat4x4f,
    shadowMatrix: mat4x4f,
    inv: mat4x4f,
    eye: vec4f,
    sun: vec4f,
    light: vec4f,
    boat: vec4f,
    lens: vec4f,
    viewport: vec4f,
    other: vec4f,
    taps: array<vec4f,10>,
    weather: vec4f,
    soles: array<vec4f,4>,
}
struct Model {
    a: vec4f, b: vec4f, c: vec4f,
    origin: vec4f, extent: vec4f,
}
struct Varying {
    @builtin(position) clip: vec4f,
    @location(0) P: vec3f,
    @location(1) N: vec3f,
    @location(2) albedo: vec3f,
    @location(3) local: vec3f,
    @location(4) uv: vec2f,
    @location(5) @interpolate(flat) layer: vec4f,
}
struct Quad {
    @builtin(position) clip: vec4f,
    @location(0) st: vec2f,
}
@group(0) @binding(0) var<uniform> u: Scene;
@group(0) @binding(1) var<storage,read> model: array<Model>;
@group(0) @binding(2) var<storage,read> materials: array<vec4f>;
@group(0) @binding(3) var<storage,read> steps: array<f32>;
@group(0) @binding(4) var maps: texture_2d_array<f32>;
@group(0) @binding(5) var linearSampler: sampler;
@group(1) @binding(0) var shadows: texture_depth_2d;
@group(1) @binding(1) var comparison: sampler_comparison;
@group(2) @binding(0) var reflection: texture_2d<f32>;
@group(2) @binding(1) var baseMap: texture_2d<f32>;
@group(2) @binding(2) var underneath: texture_depth_2d;
@group(2) @binding(3) var clamped: sampler;

@vertex fn vertex(
    @location(0) coord: vec4u,
    @location(1) nrm: vec4f,
    @location(2) tint: vec4f,
    @location(3) rawUV: vec2f,
    @builtin(vertex_index) v: u32,
    @builtin(instance_index) instance: u32
) -> Varying {
    let o = model[instance];
    let m = mat3x3f(o.a.xyz, vec3f(o.a.w,o.b.xy), vec3f(o.b.zw,o.c.x));
    var local = o.origin.xyz + o.extent.xyz * vec3f(coord.xyz);
    var normal = nrm.xyz;
    if (o.extent.w >= 1.) {
        let j = (v-u32(o.origin.w))*6u + u32(o.extent.w)-1u;
        local = vec3f(steps[j],steps[j+1u],steps[j+2u]);
        normal = vec3f(steps[j+3u],steps[j+4u],steps[j+5u]);
    }
    let p = m*local+o.c.yzw;
    let n = m*(normal/max(vec3f(1e-18),vec3f(dot(m[0],m[0]),dot(m[1],m[1]),dot(m[2],m[2]))));
    return Varying(u.vp*vec4f(p,1.),p,n,tint.rgb*tint.rgb,local,rawUV,materials[coord.w]);
}

@vertex fn screen(@builtin(vertex_index) id: u32) -> Quad {
    let st = vec2f(f32((id<<1u)&2u), f32(id&2u));
    return Quad(vec4f(st*vec2f(2.,-2.)+vec2f(-1.,1.),1.,1.), st);
}
