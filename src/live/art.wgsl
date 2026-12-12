// Fragment stages for the live Blender scene. Inputs are supplied by the
// vertex module. Colours remain linear until the final photographic pass.
fn sat(x: f32) -> f32 { return clamp(x, 0., 1.); }
fn sq(x: f32) -> f32 { return x*x; }
fn unit3(v: vec3f) -> vec3f { return v * inverseSqrt(max(1e-18, dot(v,v))); }

fn wrap289(a: vec4f) -> vec4f {
    // The lattice must wrap the same way on both banks, including x < 0.
    return a - floor(a / 289.) * 289.;
}

fn noise2(a: vec2f) -> f32 {
    let cell = floor(a);
    let t = fract(a);
    let f = t*t*(vec2f(3.) - 2.*t);
    var s = wrap289(cell.xyxy + vec4f(0., 0., 1., 1.));
    s = (s*34. + vec4f(1.))*s;
    var n = wrap289(s.xzxz + s.yyww);
    n = fract(n * (34.*n + vec4f(1.)) / 41.);
    return mix(mix(n.x, n.y, f.x), mix(n.z, n.w, f.x), f.y);
}

fn fbm(p: vec2f) -> f32 {
    return .59*noise2(p) + .27*noise2(p*2.4) + .14*noise2(p*5.31);
}

fn distanceZ(z: f32) -> f32 {
    let near = u.viewport.z;
    let far = u.viewport.w;
    return near*far / (far - z*(far-near));
}

fn readDepth(uv: vec2f) -> f32 {
    let pixel = clamp(vec2i(uv * u.viewport.xy), vec2i(0), vec2i(u.viewport.xy)-vec2i(1));
    return distanceZ(textureLoad(underneath, pixel, 0));
}

fn sky(ray: vec3f) -> vec3f {
    return studioSky(ray);
}
@fragment fn dome(i: Quad) -> @location(0) vec4f {
    let xy = i.st * vec2f(2., -2.) + vec2f(-1., 1.);
    let pos = u.inv * vec4f(xy, .85, 1.);
    return vec4f(sky(unit3(pos.xyz/pos.w - u.eye.xyz)), 1.);
}

fn haze(color: vec3f, p: vec3f, d: vec3f, dist: f32) -> vec3f {
    let time = u.eye.w;
    if(RAIN){return rainAir(color,p,d,dist);}
    if(INK){return inkAir(color,p,dist);}
    if(QICHUN){return springHaze(color,p,d,dist);}
    let density = .0022 + sat(1.-u.sun.w*.215)*.0091;
    var fog = max(0., dist-1.62) * density * (.141 + .859*smoothstep(18.,114.,dist));
    fog *= .65+.35*exp(-.038*max(0.,p.z));
    if (dist > 38.) {
        fog += smoothstep(38.,167.,dist) * (.09 + .43*fbm(p.xy*.016 + vec2f(.005,-.002)*time))
             * exp(-.058*max(0.,p.z));
    }
    if (time > 218.64 && time < 224.43 && p.y < 10.) {
        fog += smoothstep(218.69,224.2,time)*(1.-.273*(1.-smoothstep(14.,30.,dist))*(1.-smoothstep(221.8,223.8,time)))*.089*max(0.,dist-1.2)
             * (.44 + 1.08*fbm((p.xy-.41*d.xy*dist)*.089 + vec2f(-.113,.041)*time));
    }
    fog*=1.-.67*(1.-smoothstep(10.,28.,length(p.xy-vec2f(-25.6,97.9))))*smoothstep(23.,40.,dist);
    let air = vec3f(.423,.678,.99)*u.light.w +
              u.light.rgb*u.sun.w*(.021 + .21*pow(sat(dot(d,u.sun.xyz)),3.2));
    let grazing = sat(dot(d,u.sun.xyz));
    let veil = min(44.,max(0.,dist-2.)) * (.000105+.00039*grazing)
             * (.42+.32*exp(-.14*max(0.,p.z)));
    let warm = select(0.,veil, p.x > -65. && (p.y < 38. || p.y > 67.));
    return mix(air, color + warm*u.light.rgb*u.sun.w, exp(-fog));
}

fn shadeLight(p: vec3f, n: vec3f) -> f32 {
    let eps = u.other.y;
    // Orthographic shadow camera. Its clip z already spans [0,1]. Screen
    // space and sampled render targets both use a top-left origin.
    let clip = u.shadowMatrix * vec4f(p + n*(eps*.87), 1.);
    let uv = clip.xy * vec2f(.5,-.5) + vec2f(.5);
    if (any(uv < vec2f(.001)) || any(uv > vec2f(.999)) || clip.z < .001 || clip.z > .999) {
        return 1.;
    }
    let z = clip.z - eps*(.0028 + .0024*(1.-abs(dot(n,u.sun.xyz))));
    let a = vec2f(.61, -.29) / u.other.w;
    let b = vec2f(-a.y, a.x);
    return .25 * (textureSampleCompareLevel(shadows, comparison, uv+a, z)
                + textureSampleCompareLevel(shadows, comparison, uv-a, z)
                + textureSampleCompareLevel(shadows, comparison, uv+b, z)
                + textureSampleCompareLevel(shadows, comparison, uv-b, z));
}

// Tagged canopy UVs come from blender/web/canopy.py. The shadow map and
// the colour pass must cut exactly the same petals and leaves.
fn bloomCell(uv: vec2f) -> vec2f {
    var p = (fract(uv) - vec2f(.0625)) * (8./7.);
    if (uv.y > 2. && uv.x < 3.) {
        p *= select(2., 4., uv.y > 3.);
        let k = floor(p);
        p = fract(p);
        let flipCell = p.x + p.y > 1.;
        if (flipCell) { p = vec2f(1.)-p; }
        // Offset folded blossoms only. The leaf tip stays on the stem.
        if (uv.x < 2.) {
            let skew = fract(k*vec2f(.61,.34) + k.yx*vec2f(.29,.57)) - vec2f(.5);
            p += skew * vec2f(.19,.16) * (1.6 - 2.4*p.y) * select(1., -1., flipCell);
        }
    }
    return vec2f(p.x+.5*p.y-.5, p.y);
}

fn petalAxis(p: vec2f) -> f32 {
    return max(p.y, max(dot(p,vec2f(.951057,.309017)), dot(p,vec2f(.587785,-.809017))));
}

fn forestGrain(p: vec2f) -> f32 {
    let q = floor(mat2x2f(34.7,-13.65,13.65,34.7) * p);
    return fract(dot(q,vec2f(.06177,.7721))*(.6366+dot(q,vec2f(.09374,.1291))));
}

fn isFoliage(k: i32) -> bool {
    return k == 1 || k == 4 || k == 19;
}

fn discardBloom(uv: vec2f) -> bool {
    if (uv.x < 1. || uv.y < 1.) { return false; }
    if (uv.x > 3.) {
        if (uv.y < 2. || uv.y > 3.) {
            let bough = (fract(uv) - vec2f(.5,.375))*4.;
            let rr = dot(bough,bough);
            if (rr > 1.) { return true; }
            let grain = forestGrain(bough);
            if (uv.y > 3.) { return rr > .66+.126*grain; }
            let tuft = noise2(bough*4.6+vec2f(3.49,2.82));
            return rr > .19+.85*tuft+.20*grain || (grain < .106 && tuft < .51);
        }
        // A bamboo spray is a row of curved blades on one narrow twig.
        let f = (fract(uv)-vec2f(.0625))*(8./7.);
        if (f.y < .024) { return false; }
        let d = f.y/max(.01,1.-f.x);
        let blade = abs(fract(6.35*(f.x+.112*f.y*f.y))-.5);
        return blade > 1.08*d*(1.-d);
    }
    var p = bloomCell(uv);
    if (uv.x > 2.) {
        let area = p.y*(1.-p.y);
        let arch = .023*area*(1.4-3.*p.y);
        return abs(p.x-arch) > area*(.14+1.61*(1.-p.y));
    }
    p = vec2f(abs(p.x), .8660254*(p.y-.3333333)+.022);
    let s = petalAxis(p);
    return dot(p,p) - s*s + .56*sq(s-.145) > .0125;
}

fn colorBloom(uv: vec2f, rgb: vec3f) -> vec3f {
    if (uv.x < 1. || uv.y < 1.) { return rgb; }
    if (uv.x > 3.) {
        if (uv.y >= 3.) { return rgb; }
        if (uv.y >= 2.) { return rgb*1.2; }
        let bough = (fract(uv)-vec2f(.5,.375))*4.;
        return rgb*(.681-.182*dot(bough,bough)+.283*forestGrain(bough)
                         +.306*noise2(bough*4.6+vec2f(3.49,2.82)));
    }
    var p = bloomCell(uv);
    if (uv.x > 2.) {
        let x = abs(p.x);
        let rib = max(0.,1.-71.*x);
        let lateral = abs(fract(6.8*p.y-1.74*x-3.1*x*x)-.5);
        let vein = .09*max(0.,1.-12.*lateral);
        let tint = .897 + .392*p.y - .36*x + .119*p.x + .238*rib + vein;
        return rgb*tint*vec3f(1.087,.989,.924);
    }
    p = vec2f(abs(p.x), .8660254*(p.y-.3333333)+.022);
    let s = petalAxis(p);
    let r = dot(p,p);
    let core = max(0.,1.-r*25.);
    let ridge = 1.078 - min(.29,19.*(r-s*s));
    let silk = rgb * (vec3f(1.045,1.20,1.15) - core*vec3f(.18,.842,.716));
    return mix(silk*ridge, vec3f(.74,.292,.064), max(0.,1.-r*870.));
}

@fragment fn shade(i: Varying) {
    let uv = vec2f(i.uv.x, 1.-i.uv.y);
    let dx = dpdx(uv);
    let dy = dpdy(uv);
    if (isFoliage(i32(i.layer.z+.5)) && discardBloom(i.uv)) { discard; }
    if (abs(i.layer.z-6.) < .4 && i.layer.w > .5) {
        let alpha = textureSampleGrad(maps, linearSampler, uv, i32(i.layer.w)-1, dx, dy).a;
        if (alpha < .38) { discard; }
    }
}

fn lamp(v: vec3f, n: vec3f, color: vec3f, size: f32) -> vec3f {
    let r2 = dot(v,v);
    let cosine = sat(dot(v,n) * inverseSqrt(max(1e-18,r2)));
    return color * ((.33 + .67*cosine) / (.01 + size*size + r2));
}

fn interior(p: vec3f, n: vec3f) -> vec3f {
    let time = u.eye.w;
    var c = vec3f(0.);
    if (p.x < -140.) {
        c += lamp(vec3f(-151.548,119.917,.835)-p, n, vec3f(1.,.437,.083)*.221*
                  (1.-smoothstep(5678.,5693.,time*24.)), .07);
        c += lamp(vec3f(-149.3,119.18,2.1)-p, n, vec3f(.67,.79,1.15)*2.2, 1.51);
    } else if (p.x < -90.) {
        c += lamp(vec3f(-113.8,116.4,4.)-p, n, vec3f(1.,.834,.681)*5., 1.6);
    } else if (p.y > 38. && p.y < 67. && abs(p.x+.3) < 5.5 && p.z < 8.1) {
        c += lamp(vec3f(1.5,39.34,2.67)-p, n, vec3f(.724,.904,1.)*2.64, 2.);
        c += lamp(vec3f(-.3,48.4,2.75)-p, n, vec3f(.65,.42,.196)*2., 3.8);
        c += lamp(vec3f(-.24,62.17,5.4)-p, n, vec3f(.43,.715,1.04)*3.1, 2.5);
    } else if (p.y > 108. && p.y < 160.) {
        let night = 1.-smoothstep(.065,.54,u.light.w);
        c += lamp(vec3f(-9.16,119.65,2.36)-p, n, vec3f(1.,.82,.595)*(.25+u.light.w*3.24), 1.45);
        if (night > .001) {
            let flutter = night*(1.+.045*sin(23.*time)+.025*sin(42.1*time));
            c += lamp(vec3f(-7.533,121.065,.622)-p, n, vec3f(1.,.418,.089)*flutter*.41, .085);
            c += lamp(vec3f(-7.62,120.31,1.32)-p, n, vec3f(1.,.518,.175)*night*.78, .78);
            c += lamp(vec3f(-6.4,122.96,2.09)-p, n, vec3f(.55,.706,.94)*night*2.1, 1.4);
            c += lamp(vec3f(6.759,120.642,2.23)-p, n, vec3f(1.,.391,.101)*.75*flutter, .42);
            c += lamp(vec3f(5.11,123.14,1.43)-p, n, vec3f(1.,.316,.063)*.39*flutter, .31);
        }
    }
    return c;
}

@fragment fn paint(i: Varying) -> @location(0) vec4f {
    let p = i.P;
    let k = i32(i.layer.z+.5);
    let st = vec2f(i.uv.x, 1.-i.uv.y);
    // Derivatives are defined across the entire quad, before either discard
    // or per-material control flow. Explicit gradients retain mip filtering.
    let dx = dpdx(st);
    let dy = dpdy(st);
    let px = dpdx(p);
    let py = dpdy(p);
    if (u.other.z == 2. && p.z < u.other.x) { discard; }
    let leaf = isFoliage(k);
    if (leaf && discardBloom(i.uv)) { discard; }

    let ray = p-u.eye.xyz;
    let dist = length(ray);
    let d = ray / max(.00001,dist);
    let norm = unit3(i.N);
    let n = select(norm, -norm, dot(d,norm)>0.);
    var c = i.albedo;
    var rough = i.layer.x;
    if (i.layer.w > 0.) {
        let index = i32(i.layer.w)-1;
        if (i.layer.y < 0.) {
            // World-space triplanar rock textures. n^6 without a vector pow.
            let factor = vec3f(-i.layer.y, i.layer.y, i.layer.y);
            let v = p*factor;
            let gx = px*factor;
            let gy = py*factor;
            let n2 = n*n;
            let n6 = n2*n2*n2;
            let w = n6 / max(.0001,n6.x+n6.y+n6.z);
            c *= w.x*textureSampleGrad(maps, linearSampler, vec2f(-v.y,v.z), index, vec2f(-gx.y,gx.z), vec2f(-gy.y,gy.z)).rgb
               + w.y*textureSampleGrad(maps, linearSampler, v.xz, index, gx.xz, gy.xz).rgb
               + w.z*textureSampleGrad(maps, linearSampler, v.xy, index, gx.xy, gy.xy).rgb;
        } else {
            let tex = textureSampleGrad(maps, linearSampler, st, index, dx, dy);
            if (tex.a < .38) { discard; }
            c *= tex.rgb;
        }
    }

    if(INK){
        let field=inkSubject(c,p,n,d,i.layer,interior(p,n),shadeLight(p,n),i.local);
        let airLength=select(dist,dist*sat((p.z-u.other.x)/max(.001,p.z-u.eye.z)),u.other.z==2.);
        return vec4f(inkAir(field,p,airLength),inkEdge(i32(i.layer.z+.5)));
    }
    if(QICHUN){
        if(leaf){c=colorBloom(i.uv,c);}
        let field=springSubject(c,p,n,d,i.layer,interior(p,n),shadeLight(p,n),i.local);
        let airLength=select(dist,dist*sat((p.z-u.other.x)/max(.001,p.z-u.eye.z)),u.other.z==2.);
        return vec4f(springHaze(field,p,d,airLength),1.);
    }
    let q = i.local.xy + i.local.zz*vec2f(.393,.822);
    let skin = k == 5;
    switch k {
        case 1: {
            c = colorBloom(i.uv,c) * select(vec3f(.82,.84,.77), vec3f(.97,.756,.839), c.r > c.g*1.12);
        }
        case 4: {
            c = colorBloom(i.uv,c);
            c *= mix(vec3f(.52,.61,.56), vec3f(1.04,1.,.89), fbm(p.xy*.61)) *
                 (.61+.39*smoothstep(0.,.28,i.local.z));
        }
        case 19: { c = colorBloom(i.uv,c); }
        case 3: {
            c = mix(vec3f(.017,.042,.024), vec3f(.12,.161,.081), fbm(q*.089)) * (.61+.8*noise2(q*.88));
        }
        case 8: {
            c *= .71 + .38*fbm(i.uv*72.) + .12*sin(i.uv.x*921.+17.*noise2(i.uv*33.));
        }
        case 9: {
            if ((abs(p.x)<14. && p.y<47.) || (p.x < -11. && p.y>84. && p.y<110.)) {
                let wet = 1. - smoothstep(.014,.22,p.z+.064*(noise2(q*.86)-.41));
                c *= 1.-.27*wet;
                rough = mix(rough,.29,wet);
            }
        }
        case 16: { c *= .66+.53*fbm(q*3.1)+.14*noise2(q*231.); }
        case 17, 18, 10: { c *= .72+.48*noise2(q*vec2f(236.,47.)); }
        case 26: { c *= .65+.54*fbm(q*1.04); }
        case 20, 21: {
            var foam = 1.;
            if (k == 20) { foam = .66*noise2(p.xz*31. + vec2f(0.,u.eye.w*3.8)); }
            c = mix(vec3f(.049,.123,.11), vec3f(.396,.539,.476), foam);
        }
        default: {}
    }

    let nd = dot(n,u.sun.xyz);
    let nv = sat(-dot(n,d));
    let flower = k==1 && c.r>c.g*1.12;
    let transmit = select(.45,.62,flower);
    let diffuse = select(select(sat(nd), sat((nd+.31)/1.31), skin),
                         .072+.69*sat(nd)+transmit*sat(-nd), leaf);
    let vis = shadeLight(p,n);
    if (flower) {
        c *= mix(vec3f(1.12,.98,.98),vec3f(.88,.78,.81),smoothstep(.25,.88,vis));
    }
    let shadowXY = p.xy-p.z*u.sun.xy/max(.43,u.sun.z)+vec2f(-.48,.253)*u.eye.w;
    let passing = smoothstep(.54,.72,fbm(shadowXY*.043));
    let direct = u.light.rgb * (u.sun.w*.3183*vis)*mix(1.,1.33-.46*passing,smoothstep(.35,.64,u.light.w));
    var indirect = mix(vec3f(.237,.196,.144), vec3f(.67,.789,.941), .5+.5*n.z)*u.light.w;
    indirect *= select(mix(.72,1.,vis), .85, leaf);
    if (k == 19 || k == 3) { indirect *= .71; }
    if (skin) {
        let key = select(vec3f(-.68,-.56,.51),vec3f(.59,.67,.48),p.y<118.);
        indirect += (vec3f(.132,.083,.055)+vec3f(.381,.301,.241)*sat(dot(n,key)))*u.light.w;
        if (p.y>118. && p.x> -13.) {
            let edge=unit3(vec3f(-5.96,122.62,2.12)-p);
            indirect += vec3f(.18,.214,.28)*u.light.w*sat(dot(n,edge));
        }
    }
    if (p.y > 38. && p.y < 66. && abs(p.x) < 6. && p.z < 8.) { indirect *= .39; }
    if (p.y>86. && p.x> -48. && p.z<5.){
        let side = sat(dot(n,normalize(vec3f(.43,-.86,.32))));
        let shore = 1.-smoothstep(4.,7.3,length(p.xy-vec2f(-25.73,97.8)));
        indirect += (vec3f(.239,.321,.478)*u.light.w + vec3f(.51,.46,.351)*side*u.sun.w*.126)*shore;
        indirect += vec3f(.162,.135,.097)*u.light.w*(.33+.67*side)*smoothstep(106.,111.,p.y);
    }
    var result = c * (indirect + direct*diffuse + interior(p,n));
    let spec = pow(sat(dot(n,unit3(u.sun.xyz-d))), mix(243.,12.,rough));
    result += direct * spec * select(.013+.108*sq(1.-rough), .014, leaf);
    if (k == 6 || k == 25 || k == 23 || k == 26) {
        let scale = select(select(select(.8,.23,k==26),.63,k==23),1.21,k==25);
        let catchlight = sat(dot(n,unit3(vec3f(-.45,-.6,.74)-d)));
        result += scale*u.light.w*vec3f(.82,.91,1.)*pow(catchlight,select(95.,221.,k==25));
    }
    if (k == 8 || k == 10 || k == 18 || skin) {
        result += vec3f(.86,.91,1.)*u.light.w*.046*sq(1.-nv)*(1.-nv);
    }
    if (k == 27 || k == 22) {
        result = mix(vec3f(.26,.41,.4)*u.light.w, sky(reflect(d,n)), .2+.8*sq(1.-nv)) + direct*spec*.6;
    }
    if (k == 14) { result += c*(.02+.91*(1.-smoothstep(.11,.56,u.light.w)))*i.layer.y; }
    else if (k == 15) { result += c*(.89+.15*sin(23.*u.eye.w))*max(2.,i.layer.y); }
    else { result += c*max(0.,i.layer.y); }
    if(RAIN){result=stormCoat(result,p,d,n,k,vis);}
    // The mirror ray only travels through air between the surface and
    // the reflected object. 'water' accounts for the other segment.
    let airDist = select(dist,dist*sat((p.z-u.other.x)/max(.001,p.z-u.eye.z)),u.other.z==2.);
    return vec4f(haze(result,p,d,airDist),1.);
}

@fragment fn water(i: Varying) -> @location(0) vec4f {
    let p = i.P;
    let time = u.eye.w;
    let boat = u.boat;
    let ray = p - u.eye.xyz;
    let dist = length(ray);
    let d = ray / max(.00001, dist);
    let uv = i.clip.xy / u.viewport.xy;
    let flow = currentAt(p,boat);
    var slope = flow.xy;
    var foam = flow.z;
    for (var j = 0u; j < 10u; j++) {
        let tap = u.taps[j];
        let dt = tap.w;
        if (tap.z <= 0. || dt >= 1.63) { continue; }
        let r = p.xy-tap.xy;
        let r2 = dot(r,r);
        // At the end of the tap lifetime the wavefront is still within
        // 1.03 m. Omit only the negligible outer tail of the Gaussian.
        if (r2 > 3.61) { continue; }
        let radius = sqrt(r2);
        let ring = radius - .63*dt + .018*(noise2(p.xy*9.-vec2f(dt*.08))-.5);
        let a = tap.z*(1.-smoothstep(.57,1.63,dt));
        let h = .31*cos(61.*ring)*exp(-sq(ring/(.058+.088*dt)));
        slope += r/max(.006,radius)*a*h/(1.+2.23*dt);
        foam += a*noise2(p.xy*113.+vec2f(dt*4.))*exp(-14.*abs(radius-.028)-5.82*dt);
    }
    if(RAIN){slope+=rainRipples(p.xy,dist);}
    let n = unit3(vec3f(-slope,1.));
    let angle = sat(dot(-d,n));
    let edge = 1.-angle;
    let fresnel = .022+.978*sq(sq(edge))*edge;
    // Both captures have their first row at the top. The mirror view
    // already flips world Z, so only the displacement's Y sign changes.
    let delta = -slope*vec2f(.19,.36);
    let reflectedUV = clamp(uv+delta, vec2f(.001), vec2f(.999));
    let reflected = textureSampleLevel(reflection,clamped,reflectedUV,0.).rgb;
    var refr = clamp(uv-delta*.39, vec2f(.001), vec2f(.999));
    let here = distanceZ(i.clip.z);
    var back = readDepth(refr);
    if (back < here) {
        refr = uv;
        back = readDepth(uv);
    }
    let depth = clamp((back-here)*max(.37,angle),0.,4.);
    let stone = textureSampleLevel(baseMap,clamped,refr,0.).rgb;
    let vis = shadeLight(p,n);
    let rgb = studioWater(p,d,n,stone,reflected,depth,angle,fresnel,vis,foam);
    return vec4f(haze(rgb,p,d,dist),select(1.,.36,INK));
}

fn lum(c: vec3f) -> f32 { return dot(c,vec3f(.2126,.7152,.0722)); }

// Precomputed 12-point golden-angle spiral, with screen Y reversed.
// The depth-aware focus kernel and contact occlusion share the same taps.
const aperture = array<vec2f,12>(
    vec2f(.28867513, 0.),
    vec2f(-.30102869, -.27576873),
    vec2f(.04370964, .49808580),
    vec2f(.35128678, -.45818220),
    vec2f(-.63563127, .11242575),
    vec2f(.59661896, .37953368),
    vec2f(-.19826177, -.73758091),
    vec2f(-.37634539, .72459010),
    vec2f(.81348378, -.29705915),
    vec2f(-.84379806, -.34833628),
    vec2f(.40577364, .86718765),
    vec2f(.29931776, -.95415349),
);

@fragment fn finish(i: Quad) -> @location(0) vec4f {
    let st = i.st;
    let z = readDepth(st);
    let source = textureSampleLevel(baseMap,clamped,st,0.);
    var c = source.rgb;
    let lens = u.lens;
    let focal = .001*lens.x;
    let size = sq(focal)/max(.01,lens.z*(lens.y-focal))*abs(1.-lens.y/z)*u.viewport.x/.072;
    let radius = select(clamp(.683+.72*size,.76,9.),clamp(.7+.46*size+.54*(1.-source.a),.77,4.),INK);
    let zone = clamp(.12*z,.008,.25);
    let invSize = vec2f(1.) / u.viewport.xy;
    let invZ = 1./z;
    var weight = 1.;
    var ao = 0.;
    var edge = 0.;
    for (var k = 0u; k < 12u; k++) {
        let v = aperture[k]*invSize;
        let sampleUV = st + v*radius;
        let z1 = readDepth(sampleUV);
        if(INK){
            let farther = readDepth(st+v*clamp(.00076*u.viewport.x,1.08,2.6));
            edge+=smoothstep(.028,.154,(farther-z)*invZ);
        }
        let w = 1.-.91*smoothstep(.02,.14,abs(z-z1)*invZ);
        c += textureSampleLevel(baseMap,clamped,sampleUV,0.).rgb*w;
        weight += w;
        let dd = z-readDepth(st+v*10.);
        ao += smoothstep(zone*.06,zone*.36,dd)*(1.-smoothstep(zone,zone*3.,dd));
    }
    if(INK){return vec4f(inkPrint(c/weight,st*u.viewport.xy,ao,edge,z,source.a,size*1920./u.viewport.x),1.);}
    let center = st-vec2f(.5);
    var plate = c/weight;
    if(RAIN && u.weather.x>.008){
        let pos = u.inv * vec4f(center*vec2f(2.,-2.),.85,1.);
        let axis = u.inv * vec4f(0.,0.,.85,1.);
        let ray = unit3(pos.xyz/pos.w-u.eye.xyz);
        let front = unit3(axis.xyz/axis.w-u.eye.xyz);
        plate=showers(plate,ray,z/max(.1,dot(front,ray)),lens,u.viewport.x);
    }
    return vec4f(studioGrade(plate,dot(center,center),lens.w,ao),1.);

}
