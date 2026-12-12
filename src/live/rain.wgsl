// 听雨 · the same optical controls drive WebGPU and WebGL.
// Weather stores rainfall, residual wetness, warm backlight and shelter.
fn stormSky(d: vec3f) -> vec3f {
    let wet: f32 = u.weather.x;
    let amber: f32 = u.weather.z;
    let az: f32 = sat(dot(d,u.sun.xyz));
    let h: f32 = sat(d.z);
    let q: vec2f = d.xy*((.813+.717*h)/max(.066,h+.012))+u.eye.w*vec2f(.0116,-.0042);
    let a: f32 = fbm(q*1.592+vec2f(.32*fbm(q*.981)));
    let b: f32 = fbm(q*3.218+vec2f(2.*a)+vec2f(.013,-.006)*u.eye.w);
    let layer: f32 = smoothstep(.28,.823,.58*a+.42*b);
    let grey: vec3f = mix(vec3f(.233,.353,.458),vec3f(.582,.749,.787),exp(-h*3.71));
    let pearl: vec3f = mix(vec3f(.119,.287,.491),vec3f(2.08,1.551,.869),exp(-h*5.19));
    let cloud: vec3f = mix(vec3f(.88,1.02,1.071),vec3f(2.19,1.765,1.267),amber);
    let field: vec3f = mix(mix(grey,pearl,amber),cloud,layer*(1.-wet*.37))*(1.-.37*wet);
    let shaft: f32 = .063*pow(az,3.)+.141*pow(az,27.)+.49*pow(az,156.);
    let disc: f32 = 5.8*pow(az,1806.)+15.*smoothstep(.99975,.999974,az);
    return field*u.light.w*1.42+(shaft+disc)*u.sun.w*u.light.rgb*(1.-.815*layer)*(1.-.877*wet);
}

fn rainAir(c: vec3f, p: vec3f, d: vec3f, dist: f32) -> vec3f {
    let wet: f32 = u.weather.x;
    let az: f32 = sat(dot(d,u.sun.xyz));
    let ray: vec3f = p-d*dist*.55;
    let low: f32 = exp(-.171*max(0.,.5*ray.z+.5*p.z));
    var extinction: f32 = max(0.,dist-.55)*(.00151+.0082*wet+.0027*low);
    if(dist>5.){
        let g: f32 = fbm(ray.xy*.057+vec2f(.036,-.023)*u.eye.w);
        extinction+=smoothstep(7.,85.,dist)*(.09+.31*low)*smoothstep(.34,.968,g)*(.38+.96*wet);
        if(u.eye.w>=218.64 && u.eye.w<224.438){
            extinction+=max(0.,dist-2.31)*(.023+.107*low)*smoothstep(218.64,223.79,u.eye.w)*(.311+g);
        }
    }
    if(u.eye.w>240.48){extinction*=1.-.248*smoothstep(240.48,243.82,u.eye.w);}
    if(u.weather.w>.8 && dist<17.){extinction*=.29;}
    let air: vec3f = mix(vec3f(.256,.457,.551),vec3f(.617,.737,.78),u.weather.z);
    let flare: vec3f = u.light.rgb*u.sun.w*(.021+.29*pow(az,4.3)+.23*pow(az,21.));
    return mix(c,air*u.light.w+flare,1.-exp(-extinction));
}

fn stormCoat(c: vec3f, p: vec3f, d: vec3f, n: vec3f, k: i32, vis: f32) -> vec3f {
    if(k==14 || k==15){return c*vec3f(1.321,1.09,.718);}
    let nv: f32 = sat(dot(n,-d));
    var absorb: f32 = .97;
    if(k==5){absorb=.079;}
    if(k==18 || k==27 || k==28){absorb=.36;}
    let damp: f32 = u.weather.y*absorb*(1.-.868*u.weather.w);
    let coat: f32 = damp*(.163+.837*smoothstep(-.39,.94,n.z))*(.32+.68*vis);
    let glint: f32 = pow(sat(dot(n,normalize(u.sun.xyz-d))),134.);
    let edge: f32 = 1.-nv;
    var rainColor: vec3f = c*(1.-damp*.235)+u.sun.w*u.light.rgb*(glint*coat*vis*.301);
    if(coat>.055 && reflect(d,n).z>.01){
        let tint: vec3f = mix(vec3f(.272,.531,.681),vec3f(.906,.713,.485),u.weather.z*.59);
        var sheen: f32 = .023+.92*sq(sq(edge))*edge;
        if(n.z>.721 && p.z<.98){
            let tex: vec2f = p.xy*3.7+n.xy*.61;
            sheen+=.091*smoothstep(.429,.741,noise2(tex)+.15*noise2(tex*5.67));
        }
        rainColor+=tint*u.light.w*coat*sheen;
    }
    if(k==5){rainColor+=vec3f(.136,.052,.023)*(.161+.52*u.weather.z+.24*u.weather.w)*pow(edge,2.74);}
    return rainColor;
}

// Stable arithmetic hashes, including on GPUs with reduced trig precision.
fn showersSeed(q: vec2f) -> vec3f {
    var r: vec3f = fract(q.xyx*vec3f(.1031,.11369,.13787));
    r+=vec3f(dot(r,r.yzx+vec3f(23.031)));
    return fract((r.xxy+r.yzz)*r.zyx);
}
fn showersRing(p: vec2f, rate: f32, drift: f32) -> vec2f {
    let q: vec2f = p*rate+vec2f(drift,3.1*drift);
    let cell: vec2f = floor(q);
    let a: vec3f = showersSeed(cell);
    let clock: f32 = u.eye.w*(1.37+.71*a.x)+a.y;
    let b: vec3f = showersSeed(cell+floor(clock)*vec2f(.471,1.38));
    if(b.z>u.weather.x){return vec2f(0.);}
    let phase: f32 = fract(clock);
    let v: vec2f = fract(q)-vec2f(.31)-.38*b.xy;
    let r: f32 = length(v);
    let front: f32 = r-.327*phase;
    let amp: f32 = smoothstep(0.,.061,phase)*(1.-smoothstep(.293,.946,phase))*(1.-smoothstep(.224,.308,r));
    return v/max(.007,r)*cos(front*133.)*exp(-sq(front*18.73))*amp*.077;
}
fn rainRipples(p: vec2f, dist: f32) -> vec2f {
    if(u.weather.x<.022 || dist>24.){return vec2f(0.);}
    return (showersRing(p,1.312,2.03)+showersRing(p,2.106,3.354))*(1.-smoothstep(7.,24.,dist));
}

// A sheared 3D lattice, in metres. Each layer is intersected by the
// actual viewing ray. The depth buffer terminates the rain at the boat,
// leaves, people or river. The shutter traces only a short part of a fall.
fn rainLayer(origin: vec2f, dir: vec2f, z: f32, extent: f32, lensData: vec4f, width: f32) -> f32 {
    if(abs(dir.y)<.087){return 0.;}
    let stepDir: f32 = sign(dir.y);
    let first: f32 = floor(origin.y*.86+.5*stepDir);
    let gate: f32 = lensData.x*.0005/max(1.,lensData.z);
    var total: f32 = 0.;
    for(var k: i32 = 0; k<10; k++){
        let layer: f32 = first+f32(k)*stepDir;
        let dist: f32 = (layer/.86-origin.y)/dir.y;
        if(dist>extent+.023 || dist>17.5){break;}
        if(dist<.19){continue;}
        let x: f32 = (origin.x+dist*dir.x)*3.14;
        let cell: vec2f = vec2f(floor(x),layer);
        let curve: vec3f = showersSeed(cell);
        let h: f32 = u.eye.z+z*dist+(5.62+2.13*curve.x)*u.eye.w+3.61*curve.y;
        let b: vec3f = showersSeed(cell+floor(h)*vec2f(1.712,.5491));
        if(b.z>.127+.693*u.weather.x){continue;}
        let across: f32 = (fract(x)-.128-.744*b.x)/3.14;
        let radius: f32 = .00118+.00121*curve.z;
        let blur: f32 = gate*abs(1.-dist/lensData.y)*.618;
        let w: f32 = radius+blur+25.1*dist/(lensData.x*width);
        if(abs(across)>w*2.11){continue;}
        let dv: f32 = fract(h)-.204-.574*b.y;
        let height: f32 = .047+.036*b.z+.62*blur;
        total+=exp(-sq(across/w)*1.77-sq(dv/height)*1.41)*(radius/w)*smoothstep(.16,.71,dist)*(1.-smoothstep(7.,17.5,dist));
    }
    return total*smoothstep(.087,.39,abs(dir.y));
}
fn showers(c: vec3f, ray: vec3f, extent: f32, lensData: vec4f, width: f32) -> vec3f {
    if(u.weather.x<.008 || extent<.214){return c;}
    let lean: vec2f = vec2f(.121,.033);
    let origin: vec2f = u.eye.xy+u.eye.z*lean;
    let dir: vec2f = ray.xy+ray.z*lean;
    let nearRain: f32 = rainLayer(origin,dir,ray.z,extent,lensData,width);
    let crossRain: f32 = rainLayer(origin.yx+vec2f(3.9,8.22),dir.yx,ray.z,extent,lensData,width);
    let backlit: f32 = pow(sat(dot(ray,u.sun.xyz)),7.);
    let bright: vec3f = vec3f(.622,.822,1.)*(.117+u.light.w*.819)+backlit*u.light.rgb*.59;
    return mix(c,bright,sat((nearRain+crossRain)*(.397+.64*u.weather.x)));
}
fn rainGrade(c: vec3f) -> vec3f {
    let luma: vec3f = vec3f(.2126,.7152,.0722);
    let y: f32 = dot(c,luma);
    let night: f32 = 1.-smoothstep(.085,.54,u.light.w);
    let gold: f32 = smoothstep(.169,1.14,y);
    let green: f32 = smoothstep(.02,.24,c.g-c.r)*smoothstep(.01,.118,c.g-c.b);
    let neutral: f32 = 1.-smoothstep(.03,.38,c.r-c.b);
    var tint: vec3f = mix(vec3f(.71,.948,1.149),vec3f(.914,1.001,1.021),smoothstep(.012,.192,y));
    tint=mix(tint,vec3f(1.206,1.021,.723),sat(gold*.61+u.weather.z*.63+.133*night));
    var rgb: vec3f = max(vec3f(0.),c*tint*mix(vec3f(1.),vec3f(.519,.887,1.071),u.weather.x*neutral*.35));
    rgb=mix(rgb,vec3f(dot(rgb,luma)),green*.316+.056*u.weather.x);
    let linearY: f32 = dot(rgb,luma);
    rgb=rgb*(1.65*rgb+vec3f(.039))/(rgb*(1.74*rgb+vec3f(.69))+vec3f(.132));
    rgb=mix(rgb,vec3f(dot(rgb,luma)),.075+.16*smoothstep(.35,2.75,linearY));
    rgb=mix(rgb,smoothstep(vec3f(0.),vec3f(1.),rgb),.18);
    rgb=pow(max(vec3f(0.),rgb),vec3f(.472));
    return rgb+vec3f(.018,.039,.049)*(vec3f(1.)-rgb);
}
