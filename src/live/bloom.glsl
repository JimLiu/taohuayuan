// Matching blender/web/canopy.py. No camera-facing geometry. UV 0,0 is
// reserved for unmodified geometry such as the real macro blossoms.
vec2 bloomCell(vec2 uv) {
    vec2 p = (fract(uv) - .0625) * (8.0/7.0);
    if (uv.y > 2.0 && uv.x < 3.0) {
        p *= uv.y > 3.0 ? 4.0 : 2.0;
        vec2 k = floor(p);
        p = fract(p);
        bool flipCell = p.x + p.y > 1.0;
        if (flipCell) p = 1.0-p;
        // The asymmetric lean belongs to the petals. Offsetting a folded
        // leaf this way would lop off its pointed tip at the cell boundary.
        if (uv.x < 2.0) {
            vec2 skew = fract(k*vec2(.61,.34) + k.yx*vec2(.29,.57)) - .5;
            p += skew * vec2(.19,.16) * (1.6 - 2.4*p.y) * (flipCell ? -1.0 : 1.0);
        }
    }
    return vec2(p.x + .5*p.y - .5,p.y);
}

float petalAxis(vec2 p) {
    return max(p.y, max(dot(p,vec2(.951057,.309017)),dot(p,vec2(.587785,-.809017))));
}

float forestGrain(vec2 p) {
    vec2 q = floor(mat2(34.7,-13.65,13.65,34.7)*p);
    return fract(dot(q,vec2(.06177,.7721))*(.6366+dot(q,vec2(.09374,.1291))));
}

bool discardBloom(vec2 uv) {
    if (uv.x < 1.0 || uv.y < 1.0) return false;
    if (uv.x > 3.0 && (uv.y < 2.0 || uv.y > 3.0)) {
        // Encoded, object-space boughs. The far hills have a cheaper
        // boundary and no subpixel pinholes to sparkle under movement.
        vec2 p = (fract(uv)-vec2(.5,.375))*4.;
        float rr = dot(p,p);
        if (rr > 1.) return true;
        if (uv.y > 3.) return rr > .66+.126*forestGrain(p);
        float grain = forestGrain(p);
        float tuft = noise2(p*4.6+vec2(3.49,2.82));
        return rr > .19+.85*tuft+.20*grain || (grain<.106 && tuft<.51);
    }
    if (uv.x > 3.0) {
        // A distant bamboo spray is a tapered row of curved blades on
        // a single twig. Coordinates run back from its outermost node.
        vec2 f = (fract(uv)-.0625)*(8.0/7.0);
        if (f.y < .024) return false;
        float d = f.y/max(.01,1.-f.x);
        float blade = abs(fract(6.35*(f.x+.112*f.y*f.y))-.5);
        return blade > 1.08*d*(1.-d);
    }
    vec2 p = bloomCell(uv);
    if (uv.x > 2.0) {
        float u = p.y*(1.-p.y);
        float arch = .023*u*(1.4-3.*p.y);
        return abs(p.x-arch) > u*(.14+1.61*(1.-p.y));
    }
    p = vec2(abs(p.x),.8660254*(p.y-.3333333)+.022);
    float s = petalAxis(p);
    return dot(p,p) - s*s + .56*(s-.145)*(s-.145) > .0125;
}

vec3 colorBloom(vec2 uv, vec3 rgb) {
    if (uv.x < 1.0 || uv.y < 1.0) return rgb;
    if (uv.x > 3.0 && (uv.y < 2.0 || uv.y > 3.0)) {
        if (uv.y > 3.) return rgb;
        vec2 p = (fract(uv)-vec2(.5,.375))*4.;
        return rgb*(.681-.182*dot(p,p)+.283*forestGrain(p)
                    +.306*noise2(p*4.6+vec2(3.49,2.82)));
    }
    // From afar the blades share the darker, downward-facing normal of
    // the supporting spray. Match the mean light of the separate leaves.
    if (uv.x > 3.0) return rgb*1.2;
    vec2 p = bloomCell(uv);
    if (uv.x > 2.0) {
        float x = abs(p.x);
        float rib = max(0.,1.-71.*x);
        float lateral = abs(fract(6.8*p.y-1.74*x-3.1*x*x)-.5);
        float vein = .09*max(0.,1.-12.*lateral);
        float tint = .897 + .392*p.y - .36*x + .119*p.x + .238*rib + vein;
        return rgb*tint*vec3(1.087,.989,.924);
    }
    p = vec2(abs(p.x),.8660254*(p.y-.3333333)+.022);
    float s = petalAxis(p), r = dot(p,p);
    float eye = max(0.,1.-r*25.);
    float ridge = 1.078 - min(.29,19.*(r-s*s));
    vec3 silk = rgb * (vec3(1.045,1.20,1.15) - eye*vec3(.18,.842,.716));
    return mix(silk*ridge,vec3(.74,.292,.064),max(0.,1.-r*870.));
}
