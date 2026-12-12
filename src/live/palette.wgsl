// Palette and light functions shared by the WebGPU and WebGL fragment stages.
// The WebGL build maps typed signatures to GLSL. Avoid implicit vector splats.
// 墨渡. The C++ brush has already assigned pigments to individual vertices.
// Here every stroke is anchored to the lit 3D surface. The only screen-space
// layers are dry paper, depth-sensitive outlines and a soft brush bleed.
fn paperBase() -> vec3f {
    return vec3f(.971,.945,.857);
}
fn inkSky(d: vec3f) -> vec3f {
    let ray: vec2f = d.xy / max(.09,d.z+.18);
    let mist: f32 = fbm(ray*vec2f(.72,1.53)+vec2f(.009,-.0043)*u.eye.w);
    return paperBase()-vec3f(.177,.114,.039)*(.231+sat(d.z)*.23)*smoothstep(.11,.72,mist);
}
fn inkAir(color: vec3f, p: vec3f, dist: f32) -> vec3f {
    let nightFog: f32 = 1.-smoothstep(.14,4.67,u.sun.w);
    let swirl: vec2f = p.xy*.052+vec2f(.047,-.0081)*u.eye.w;
    let valley: f32 = smoothstep(.28,.69,fbm(swirl+vec2f(.003,.121)*p.z));
    let curl: f32 = (.56+1.03*valley)*exp(-.075*max(.0,p.z));
    let wet: f32 = .012+.00179*nightFog+.0043*curl;
    let wash: f32 = max(0.,dist-2.)*(.195+.733*smoothstep(4.,59.,dist))*wet;
    var air: f32 = 1.-exp(-wash);
    if(u.eye.w>218.64 && u.eye.w<224.438 && p.y<10.){
        air=1.-(1.-air)*exp(-(.04+.15*curl)*smoothstep(218.65,224.2,u.eye.w)*max(.0,dist-2.));
    }
    return mix(color,paperBase()+vec3f(-.021,-.011,.006)*valley,air);
}
fn inkSubject(alb: vec3f, pos: vec3f, n: vec3f, d: vec3f, layer: vec4f,
              lamps: vec3f, vis: f32, localPos: vec3f) -> vec3f {
    let k: i32 = i32(layer.z+.5);
    let day: f32 = smoothstep(.072,.56,u.light.w);
    let q: vec2f = localPos.xy+localPos.zz*vec2f(-.261,.664);
    let v: f32 = sat(-dot(n,d));
    let nd: f32 = dot(n,u.sun.xyz);
    let brush: f32 = fbm(q*vec2f(7.21,1.72)+vec2f(1.103,2.11)*localPos.z);
    let key: f32 = .36+.216*n.z+.51*nd*vis+.197*vis;
    let cut: f32 = sat(key+.12*(brush-.5));
    let value: f32 = .137*smoothstep(.221,.266,cut)+.17*smoothstep(.53,.624,cut)+.142*smoothstep(.771,.858,cut)+.551*cut;
    let dry: f32 = .28*brush+.72*noise2(q*vec2f(18.41,5.14)+vec2f(.923,.061)*brush);
    var c: vec3f = sqrt(max(vec3f(0.),alb));
    if(k==25){
        let y: f32 = dot(c,vec3f(.239,.666,.095));
        let dark: vec3f = mix(vec3f(.017,.027,.031),vec3f(.269,.132,.051),smoothstep(.085,.313,y));
        let spec: f32 = pow(sat(dot(n,normalize(vec3f(-.34,-.21,.86)-d))),65.);
        return mix(dark,paperBase()*1.43,max(spec,smoothstep(.307,.571,y)));
    }
    if(k==30){
        let cleft: f32 = 1.-smoothstep(.004,.011,abs(localPos.x));
        let horn: f32 = smoothstep(.004,.101,localPos.z)*(.36+.61*v)*(.74+.26*vis);
        return mix(vec3f(.066,.091,.091),vec3f(.437,.382,.297),horn)*(1.-.68*cleft);
    }
    if(k==19 || k==3) {
        let face: vec2f = pos.xy*vec2f(.132,.188)+pos.zz*vec2f(.0183,.094);
        let smoke: f32 = fbm(face);
        let ledge: f32 = fbm(face*vec2f(7.8,2.03)+vec2f(1.71*smoke));
        let stones: f32 = .154+.57*smoke+.298*ledge+.09*nd;
        if(k==3){return mix(vec3f(.121,.202,.229),paperBase(),sat(stones));}
        return mix(vec3f(.073,.165,.17),vec3f(.619,.714,.641),sat(.21*value+.71*smoke+.21*ledge-.163));
    }
    if(k==9 || k==7 || k==17){
        c=mix(c,vec3f(dot(c,vec3f(.237,.666,.097))),.392);
        c+=vec3f(.069,.095,.118)+vec3f(.093*brush);
    }
    var pigment: vec3f = mix(c*vec3f(.58,.661,.682),c*vec3f(1.14,1.11,1.022),value);
    var water: f32 = .058+.167*value;
    if(k==1 || k==4){
        if(c.x>1.1*c.y){
            pigment=c*(.884+.193*value);
            water=.078+.203*brush;
        }else{
            pigment=mix(pigment,pigment*vec3f(1.14,1.,.862),key*.57);
            water=.036+.242*dry;
        }
    }
    if(k==5){
        let facial: f32 = dot(c,vec3f(.33,.562,.108));
        let earth: vec3f = mix(c,vec3f(facial*1.08,facial,facial*.96),.413);
        pigment=mix(earth*vec3f(.967,.93,.901),earth*vec3f(1.149,1.14,1.096),value);
        water=.06+.16*value;
    }
    if(k==6 || k==10){water=.009+.074*value;}
    if(k==8 || k==17 || k==18 || k==16){
        pigment*=.951+.105*dry;
    }
    let rim: f32 = 1.-smoothstep(.01,.208,v+.027*brush);
    var color: vec3f = mix(pigment,paperBase(),water);
    var line: f32 = 1.;
    if(k==1 || k==4 || k==19){line=.238;}
    if(k==5){line=.659;}
    color=mix(color,vec3f(.046,.078,.094),line*rim*(.352+.28*dry));
    if(k==9 || k==16 || k==17 || k==7 || k==0 || k==4){
        let grey: f32 = dot(color,vec3f(.239,.666,.095));
        let brush2: f32 = noise2(q*vec2f(1.714,1.514)+vec2f(.113*brush,0.));
        var density: f32 = sat(1.31*grey-.109+.086*dry+.217*brush2-.143);
        if(k==9){density=sat(.073+1.074*density+.114*(brush2-.49));}
        if(k==16){density=sat(.091+1.092*density+.091*(brush2-.49));}
        if(k==7){density=sat(.961*density-.117);}
        var opacity: f32 = .757;
        if(k==4){density=sat(density+.059);opacity=.607;}
        if(k==0){opacity=.387;}
        let glaze: vec3f = mix(vec3f(.033,.061,.075),paperBase(),density);
        color=mix(color,glaze,opacity);
    }
    if(k==1 && c.x>1.1*c.y){
        color=mix(color,vec3f(.71,.118,.118),.335*smoothstep(.514,.78,brush));
    }
    if(pos.y>42. && pos.y<65. && abs(pos.x)<3.22){
        let gorge: f32 = smoothstep(42.,47.,pos.y)*(1.-smoothstep(58.,65.,pos.y));
        color=mix(color,vec3f(.023,.062,.08),gorge*(.52-.216*value+.12*(dry-.5)));
    }
    if(u.soles[0].w>0. && n.z>.42 && pos.z<.23 && pos.y>78. && pos.y<91.){
        var contact: f32 = 0.;
        for(var foot: i32 = 0; foot<4; foot++){
            let delta: vec3f = pos-u.soles[foot].xyz;
            if(abs(delta.x)>.35 || abs(delta.y)>.44){continue;}
            let scale: f32 = 1.+max(0.,-delta.z)*4.5;
            let r2: f32 = (sq(delta.x/.116)+sq((delta.y-.015)/.172))/sq(scale);
            let trace: f32 = smoothstep(-.105,-.005,delta.z)*(1.-smoothstep(.012,.065,delta.z));
            contact=max(contact,trace*(.74*exp(-1.07*r2)+.23*exp(-.31*r2)));
        }
        color=mix(color,vec3f(.056,.076,.071),contact*(.86+.125*brush));
    }
    let warm: f32 = sat(.8*lamps.r-.17*lamps.b);
    if(k==14 || k==15){return vec3f(1.,.738,.29);}
    if(k==20 || k==21 || k==22 || k==27){return mix(color,paperBase(),.771);}
    return mix(color,vec3f(1.23,.831,.359),(.083+.86*(1.-day))*warm);
}
fn inkWater(p: vec3f, n: vec3f, base: vec3f, mirror: vec3f, depth: f32, angle: f32, lit: f32, foam: f32) -> vec3f {
    let t: f32 = u.eye.w;
    let flow: vec2f = p.xy+vec2f(-.031,.109)*t;
    let bend: f32 = fbm(flow*.794+n.xy);
    let pen: f32 = noise2(vec2f(.51,16.22)*flow+vec2f(2.19,1.81)*bend+n.xy*12.);
    let jade: vec3f = mix(vec3f(.167,.441,.457),vec3f(.859,.917,.829),.263+.165*lit+.595*bend);
    let reflected: vec3f = mix(jade,mirror,.342+.367*sq(1.-angle));
    var color: vec3f = mix(reflected,base,.88*exp(-2.73*depth));
    color=mix(color,paperBase(),sat(.731*smoothstep(.847,.943,pen)+foam*1.6));
    return color-vec3f(.109,.093,.08)*(1.-smoothstep(.062,.168,pen));
}
// The alpha channel of an opaque colour pass stores local ink retention.
// Water, petals and grass take far softer lines than wood or a dark collar.
fn inkEdge(k: i32) -> f32 {
    if(k==1 || k==4 || k==19){return .372;}
    if(k==5){return .79;}
    return 1.;
}
fn inkPrint(color: vec3f, q: vec2f, occlusion: f32, seam: f32, span: f32, pen: f32, blur: f32) -> vec3f {
    let uv: vec2f = q*vec2f(.671,1.54);
    let dry: f32 = noise2(uv);
    let fibre: f32 = noise2(uv*vec2f(.113,1.31))+dry-.996;
    let mottle: f32 = fbm(.017*q);
    let soft: f32 = max(.61*(1.-pen),smoothstep(.38,3.48,blur));
    let mark: f32 = sat(.3*seam+.06*occlusion)*pen*(1.-.62*soft);
    let night: f32 = 1.-smoothstep(.077,.487,u.light.w);
    let wash: f32 = .428+.417*smoothstep(.28,.71,mottle)+.142*dry;
    var rgb: vec3f = mix(color,vec3f(.025,.057,.073),mark*wash*exp(-span*.026));
    let y: f32 = dot(rgb,vec3f(.239,.666,.095));
    rgb=mix(rgb,paperBase(),smoothstep(.22,.901,y)*(.079+.116*soft)*(.5+.5*dry));
    rgb*=1.-.229*(1.-smoothstep(.093,.348,y));
    rgb=mix(rgb,paperBase(),.063*smoothstep(.45,.58,y));
    let flame: f32 = smoothstep(.265,.571,rgb.r-rgb.b);
    let nocturne: vec3f = rgb*vec3f(.28,.384,.49)+vec3f(.012,.037,.097);
    rgb=mix(rgb,nocturne,night*(1.-.97*flame));
    rgb+=vec3f(.026*fibre+.032*(mottle-.51));
    return clamp(rgb,vec3f(.027),vec3f(1.));
}

fn studioSky(ray: vec3f) -> vec3f {
    if(RAIN){return stormSky(ray);}
    if(INK){return inkSky(ray);}
    let sunward: f32 = sat(dot(ray,u.sun.xyz));
    let h: f32 = sat(ray.z);
    let daylight: f32 = smoothstep(.072,.5,u.light.w);
    let t: f32 = u.eye.w;
    if(QICHUN){
        let a: vec3f = mix(vec3f(1.84,1.28,.69),vec3f(.32,1.04,1.51),smoothstep(.015,.49,h));
        let uv: vec2f = ray.xy/max(.09,h+.064)+vec2f(.005*t,.3);
        let cloud: f32 = smoothstep(.52,.846,fbm(uv*.67))*smoothstep(.09,.26,h);
        let skyTint: vec3f = mix(a,vec3f(2.24,2.07,1.81),cloud*.89);
        return skyTint*daylight*(.76+.19*u.light.w) + vec3f(.026,.053,.119)*(1.-daylight)
             +u.light.rgb*u.sun.w*(.27*pow(sunward,15.)+2.7*pow(sunward,428.));
    }
    let skyTint: vec3f = mix(vec3f(1.056,1.24,1.47),vec3f(.088,.236,.559),1.-exp(-4.4*h));
    let q: vec2f = ray.xy*2.31/max(.08,h+.018)+vec2f(.0152,-.0067)*t;
    let airFlow: vec2f = vec2f(fbm(q*.82-vec2f(3.3)),fbm(q*.74+vec2f(16.2)))-vec2f(.5);
    let detail: f32 = fbm(q*4.6-.73*airFlow+vec2f(-.003*t,7.3));
    let base: f32 = .84*fbm(q*1.05+airFlow*.92+vec2f(13.2))+.16*detail;
    let fog: f32 = sat(1.-u.sun.w*.23);
    let cover: f32 = smoothstep(.41,.752,base+fog*.122)*smoothstep(.025,.255,h);
    let white: vec3f = mix(vec3f(.92,1.36,2.31),vec3f(2.81,2.84,2.87),.38+.62*sunward);
    let tint: vec3f = mix(skyTint*(1.-.23*fog),white*(.68+.86*detail),cover*.89);
    return tint*u.light.w*(.73+.67*daylight)+u.light.rgb*u.sun.w*
        (.008+.035*pow(sunward,6.)+.32*pow(sunward,68.)+8.4*pow(sunward,1121.))*(1.-.71*cover);
}

fn springHaze(color: vec3f, p: vec3f, d: vec3f, dist: f32) -> vec3f {
    let rainy: f32 = sat(1.-u.sun.w*.217);
    var fog: f32 = max(0.,dist-3.)*(.0035+.007*rainy)*(.18+.82*smoothstep(11.,89.,dist));
    var air: vec3f = mix(vec3f(.389,.924,1.16),vec3f(1.34,1.15,.88),smoothstep(92.,479.,dist));
    air *= u.light.w*1.34;
    air += u.light.rgb*u.sun.w*(.018+.076*pow(sat(dot(d,u.sun.xyz)),3.));
    if(u.eye.w>218.64 && u.eye.w<224.438 && p.y<10.){
        let t: f32 = smoothstep(218.69,224.2,u.eye.w);
        fog += t*.101*max(0.,dist-1.2)*(.34+1.18*fbm((p.xy-.36*d.xy*dist)*.077+vec2f(-.113,.041)*u.eye.w));
    }
    return mix(air,color,exp(-fog));
}

fn springSubject(alb: vec3f, p: vec3f, n: vec3f, d: vec3f, layer: vec4f,
                 lamps: vec3f, vis: f32, localPos: vec3f) -> vec3f {
    let k: i32 = i32(layer.z+.5);
    let day: f32 = smoothstep(.04,.46,u.light.w);
    let nd: f32 = dot(n,u.sun.xyz);
    let nv: f32 = sat(-dot(n,d));
    var c: vec3f = max(vec3f(.0002),alb);
    if(k==3 || k==19){
        var teal: vec3f = vec3f(.054,.418,.483);
        if(k==19){teal=mix(vec3f(.042,.346,.322),c,.094);}
        return teal*(.78+.122*n.z+.171*nd+.072*sin(.19*p.z+.042*p.x))*u.light.w*1.43;
    }
    if(k==4){c*=.69+.29*smoothstep(.0,.32,localPos.z);}
    if(k==7){c*=.96+.09*noise2(localPos.xz*vec2f(16.,142.));}
    if(k==18 || k==26 || k==23 || k==24){
        c=pow(c,vec3f(.81))*1.11;
        if(k==18){c*=1.21;}
    }
    let sunlight: vec3f = u.light.rgb*u.sun.w;
    let edge: f32 = sq(1.-nv);
    var diff: f32 = sat((nd+.102)/1.102);
    if(k==1 || k==4){diff=.036+.805*sat(nd)+.118*sat(-nd);}
    var fill: vec3f = mix(vec3f(.35,.232,.198),vec3f(.98,1.133,1.31),.5+.5*n.z)*u.light.w;
    fill *= (.45+.39*vis);
    if(abs(p.x)<6.4 && p.y>39. && p.y<66. && p.z<9.){fill*=.32;}
    if(p.x< -90.){fill*=.61;}
    let key: vec3f = normalize(vec3f(-.68,-.51,.71));
    let face: f32 = sat(dot(n,normalize(vec3f(-.71,.49,.69))));
    var lights: vec3f = sunlight*(.263*vis*diff)+fill+lamps;
    if(k==5){
        lights+=u.light.w*vec3f(.91,.61,.483)*(.19+.31*sat(dot(n,key)));
        lights+=sunlight*.053*sat(-nd)*vis;
    }
    var result: vec3f = vec3f(1.16,.784,.393)*(.03+.263*sat(nd+.09)+.29*face)*day*edge;
    if(k==8 || k==17 || k==10 || k==18 || k==5 || k==26){
        let lift: f32 = pow(sat(dot(n,normalize(key-d))),33.);
        lights+=vec3f(.937,.95,1.07)*(.194*day*sat(dot(n,key)));
        result+=vec3f(1.,.86,.67)*(.055*lift+.27*face*edge)*day;
    }
    if(k==6 || k==25 || k==11 || k==12 || layer.x<.24){
        let r: vec3f = reflect(d,n);
        let spot: f32 = pow(sat(dot(n,normalize(vec3f(-.62,-.53,.46)-d))),137.);
        result+=min(vec3f(1.28),studioSky(r))*(.3+.7*smoothstep(-.1,.54,r.z))*(.028+.251*edge)*(1.-layer.x);
        result+=spot*vec3f(1.,.941,.799)*day*.65;
    }
    if(k==27 || k==22){return mix(vec3f(.15,.64,.83)*u.light.w,studioSky(reflect(d,n)),.31+.53*edge);}
    if(k==20 || k==21){
        let t: f32 = noise2(p.xz*vec2f(24.,31.)+vec2f(0.,9.*u.eye.w));
        return mix(vec3f(.037,.464,.591),vec3f(1.03,1.22,1.33),smoothstep(.17,.85,t))*(.5+.75*u.light.w);
    }
    var emission: f32 = max(0.,layer.y);
    if(k==14){emission*=.02+.91*(1.-smoothstep(.11,.56,u.light.w));}
    if(k==15){emission=(.89+.15*sin(23.*u.eye.w))*max(2.,emission);}
    return c*(lights+vec3f(emission))+result;
}

fn studioWater(p: vec3f, d: vec3f, n: vec3f, base: vec3f, mirror: vec3f, depth: f32,
               angle: f32, fresnel: f32, lit: f32, foam: f32) -> vec3f {
    let t: f32 = u.eye.w;
    if(INK){return inkWater(p,n,base,mirror,depth,angle,lit,foam);}
    let river: bool = p.y<55.;
    let shine: f32 = pow(sat(dot(reflect(d,n),u.sun.xyz)),1560.);
    let direct: vec3f = u.sun.w*u.light.rgb*lit;
    if(QICHUN){
        let xy: vec2f = p.xy+vec2f(.004,.12)*t;
        let warp: vec2f = xy*vec2f(1.27,6.5)+vec2f(.23*noise2(xy+vec2f(.07*t)));
        let caustic: f32 = noise2(warp*.64+vec2f(t*.19,-t*.17));
        var blue: vec3f = vec3f(.061,.508,.54);
        if(river){blue=vec3f(.038,.486,.717);}
        var water: vec3f = blue*(vec3f(u.light.w*1.13)+.081*direct)*(.822+.253*noise2(xy*.4));
        water=mix(water,base*vec3f(1.14,1.03,1.17),.89*exp(-1.65*depth));
        let pale: f32 = 1.-smoothstep(.037,.207,depth);
        water+=vec3f(1.42,1.31,1.18)*(.19*pale+.74*smoothstep(.884,.997,caustic))*u.light.w;
        let ratio: f32 = .056+.59*fresnel+.141*sq(1.-angle);
        var rgb: vec3f = mix(water,mirror,ratio)+direct*min(2.4,shine*4.24);
        rgb+=vec3f(.78,.903,1.)*smoothstep(.788,.95,caustic)*(.13+.61*lit)*u.light.w;
        return mix(rgb,vec3f(1.47,1.47,1.43)*u.light.w,min(.89,foam*1.39));
    }
    let pool: bool = !river && p.z< -.101;
    let distanceMask: f32 = smoothstep(3.,10.7,length(p-u.eye.xyz));
    let vein: f32 = fbm(.181*p.xy+vec2f(-.017,.007)*t);
    var tint: vec3f = mix(vec3f(.041,.069,.062),vec3f(.104,.134,.072),vein);
    var loss: vec3f = vec3f(3.02,1.92,2.38);
    if(river){
        tint=mix(vec3f(.0077,.072,.101),vec3f(.014,.197,.212),vein);
        loss=vec3f(2.68,1.78,1.66);
    }
    if(pool){
        let gyre: vec2f = vec2f(p.x*.38+p.y*.13,p.y*.21-p.x*.07);
        let swell: f32 = fbm(gyre*.73+vec2f(-.023,.009)*t+vec2f(vein));
        tint=mix(vec3f(.004,.019,.068),vec3f(.006,.124,.186),smoothstep(.27,.821,.42*vein+.58*swell));
    }
    let deep: vec3f = tint*(vec3f(u.light.w*.66)+direct*.123);
    let sunLine: vec2f = p.xy*3.12+vec2f(vein*4.8+t*.126);
    let caustic: f32 = pow(1.-abs((noise2(sunLine)+noise2(1.37*sunLine+vec2f(t*.186)))*.5-.49),14.);
    let wet: vec3f = base*vec3f(.72,.92,.981)*(.97+.43*caustic*lit);
    let pond: vec3f = mix(deep,wet,exp(-loss*depth));
    var ratio: f32 = (fresnel+(1.-fresnel)*(.012+.028*sq(1.-angle)))*mix(.78,1.,distanceMask);
    var refl: vec3f = mirror;
    if(river || pool){refl*=mix(vec3f(1.),vec3f(1.26,1.5,1.78),smoothstep(.19,.74,angle)*distanceMask);}
    if(pool){ratio+=.016*distanceMask*(1.-ratio);refl*=vec3f(.81,.915,1.13);}
    let kink: f32 = noise2(p.xy*vec2f(42.,73.)+n.xy*4.-vec2f(.25,.48)*t);
    let glint: f32 = smoothstep(.886,.976,kink)*smoothstep(.026,.063,length(n.xy));
    var rgb: vec3f = mix(pond*vec3f(.97,.978,1.095),refl,ratio)+direct*min(3.,shine*5.3);
    rgb+=vec3f(.84,.924,1.)*glint*lit*u.light.w*.62;
    return mix(rgb,vec3f(.643,.75,.807)*(u.light.w*.64+.133*lit*u.sun.w),min(.71,foam*1.15));
}

fn studioGrade(c: vec3f, radius2: f32, ev: f32, obscured: f32) -> vec3f {
    let base: vec3f = c*exp2(ev)*(1.-.032*obscured);
    if(RAIN){return rainGrade(base*(1.045-.411*radius2));}
    if(QICHUN){
        let sceneColor: vec3f = max(vec3f(0.),base*(1.044-radius2*.271)-vec3f(.006,.005,.004));
        var rgb: vec3f = vec3f(1.)-exp(-sceneColor*1.286);
        rgb*=vec3f(.841)+.159*smoothstep(vec3f(.013),vec3f(.4),sceneColor);
        let l: f32 = dot(rgb,vec3f(.2126,.7152,.0722));
        rgb=mix(vec3f(l),rgb,1.093-.117*smoothstep(.68,1.05,l));
        rgb*=mix(vec3f(.913,.992,1.079),vec3f(1.052,1.,.952),smoothstep(.014,.62,l));
        let veil: vec3f = vec3f(.049,.038,.058);
        return pow(clamp(rgb,vec3f(0.),vec3f(1.)),vec3f(.454))*(vec3f(1.)-veil)+veil;
    }
    let day: f32 = smoothstep(.08,.56,u.light.w);
    let signal: vec3f = base*(.957-radius2*.457)*(1.+day*.108);
    let luma: vec3f = vec3f(.2126,.7152,.0722);
    let l: f32 = dot(signal,luma);
    var rgb: vec3f = signal+vec3f(.002,.004,.008)*smoothstep(.009,.081,l)*(1.-smoothstep(.123,.58,l))*day;
    rgb*=mix(vec3f(.91,.998,1.082),vec3f(1.024,1.014,.97),smoothstep(.04,.43,l));
    rgb=rgb*(1.65*rgb+vec3f(.039))/(rgb*(1.74*rgb+vec3f(.69))+vec3f(.132));
    rgb=mix(rgb,vec3f(dot(rgb,luma)),.041+.16*smoothstep(.35,2.75,l));
    rgb=mix(rgb,smoothstep(vec3f(.0),vec3f(1.),rgb),.122*day);
    rgb*=mix(vec3f(.986,1.005,1.043),vec3f(1.029,1.004,.977),smoothstep(.032,.63,dot(rgb,luma)));
    let veil: vec3f = vec3f(.025,.031,.047);
    return pow(max(rgb,vec3f(0.)),vec3f(.462))*(vec3f(1.)-veil)+veil;
}
