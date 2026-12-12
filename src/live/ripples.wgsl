// Both live back-ends use the same metre-scale wake and gravity waves.
// Return slope in xy and the coverage of small bubbles in z.
fn wavelet(at: vec2f, dir: vec2f, k: f32, gain: f32) -> vec2f {
    return dir*gain*cos(dot(at,dir)*k-sqrt(9.81*k+.000072*k*k*k)*u.eye.w);
}

fn currentAt(pos: vec3f, craft: vec4f) -> vec3f {
    let t: f32 = u.eye.w;
    let cur: vec2f = pos.xy+vec2f(.032,.09)*t;
    let eddy: vec2f = cur*vec2f(.66,.8)+vec2f(-.068,.054)*t;
    let shift: vec2f = vec2f(noise2(eddy+vec2f(4.36)),noise2(eddy.yx-vec2f(2.71)))-vec2f(.5);
    var q: vec2f = cur+.067*vec2f(noise2(cur*.87+vec2f(.12*t)),noise2(cur*.81-vec2f(.06*t)));
    let stream: bool = pos.y<55.;
    var crossed: f32 = 0.;
    if(stream){
        let cell: vec2f = cur*.291+vec2f(-.028,.017)*t;
        let curl: vec2f = vec2f(noise2(cell+vec2f(1.54)),noise2(cell.yx+vec2f(17.16)))-vec2f(.5);
        q+=.541*curl+.274*shift;
        crossed=.223+.777*smoothstep(.237,.769,noise2(cur*.394+2.97*curl+.47*shift));
    }
    var s: vec2f = wavelet(q,vec2f(.77,-.638),6.4,.013)+wavelet(q,vec2f(-.92,-.392),9.67,.011)
            +wavelet(q+.178*shift,vec2f(.162,-.987),18.22,.015-.013*crossed)
            +wavelet(q,vec2f(-.37,.929),30.3,.014)+wavelet(q,vec2f(.934,.36),42.13,.0082)
            +wavelet(q,vec2f(-.588,-.809),69.42,.0082);
    if(stream){
        s+=wavelet(q-.25*shift,vec2f(-.578,-.816),15.27,.0117*crossed);
    }else{s*=.51;}
    s*=.4+.81*noise2(cur*.89+vec2f(t*.092,0.));
    if(pos.z< -.101){s*=.68;}
    if(QICHUN){s*=.72;}
    var foam: f32 = 0.;
    if(stream && craft.z> -4.){
        let r: vec2f = pos.xy-craft.xy;
        let axis: vec2f = vec2f(cos(craft.w),sin(craft.w));
        let back: vec2f = vec2f(axis.y,-axis.x);
        let x: f32 = abs(dot(r,axis));
        let aft: f32 = dot(r,back);
        if(x<4. && aft> -4. && aft<10.){
            let warp: f32 = (noise2(pos.xy*1.45+vec2f(.08,.03)*t)-.5)*.065*smoothstep(0.,3.,aft);
            let a: f32 = x-.62-.339*(aft+1.7)+warp;
            let b: f32 = x-.42-.241*(aft-1.87)-.84*warp;
            let train: f32 = .115*cos(21.*a-.54*sin(t*2.14))*exp(-2.22*abs(a)-.18*abs(aft))*(1.-smoothstep(1.3,3.8,-aft))
                        +.143*cos(28.*b+.49*sin(t*1.32))*exp(-2.2*abs(b)-.215*abs(2.-aft))*smoothstep(1.,2.5,aft);
            var wake: vec2f = vec2f(sign(dot(r,axis)),.29)*train;
            wake+=.085*vec2f(noise2(pos.xy*18.+vec2f(.53*t))-.5,sin(8.*x-15.*aft-6.*t))
                 *(1.-smoothstep(0.,1.03,x))*exp(-.62*abs(aft-2.42));
            s+=(axis*wake.x-back*wake.y)*(1.-smoothstep(7.5,10.,aft));
            let w: f32 = x-.23*aft-.075;
            let f: f32 = exp(-sq(w/(.052+.049*max(0.,aft)))-.38*abs(aft-2.));
            foam+=smoothstep(.4,2.,aft)*f*smoothstep(.29,.93,noise2(r*46.6-vec2f(t)))*.74;
            // Cast.hull uses this exact section. Follow its bob and roll.
            if(abs(aft)<2.32 && x<.839 && !QICHUN){
                let j: f32 = abs(aft)/2.6;
                let lo: f32 = -.23+.458*pow(j,3.15);
                let hi: f32 = .349+.276*pow(j,2.35);
                let depth: f32 = pos.z-craft.z+.011*aft*sin(t*1.87)+.027*dot(r,axis)*sin(t*2.3)-lo;
                let width: f32 = (.705-.527*pow(j,2.63))*(.66+.34*sqrt(sat(depth/(hi-lo))));
                let wet: f32 = exp(-sq((x-width-.022)/.044))*smoothstep(-.011,.053,depth);
                let bubbles: f32 = noise2(pos.xy*69.+t*vec2f(-1.87,1.08));
                let head: f32 = smoothstep(.21,1.938,-aft);
                foam+=wet*(.128+.208*head)*smoothstep(.44,.82,bubbles);
                s+=wet*(.064+.176*bubbles)*(-axis*sign(dot(r,axis))+back*head*.51);
            }
        }
    }
    return vec3f(s,foam);
}
