// An orbit lit by four skies. Angles advance by whole turns over the
// 38-second interval, including waves and advected high-altitude moisture.
float3 seasons(float3 a,float3 b,float3 c,float3 d,float4 weights){
    return a*weights.x+b*weights.y+c*weights.z+d*weights.w;
}
float3 yearSky(float3 d,constant Params &u){
    float4 w=u.motion;
    float h=saturate(d.z);
    float a=saturate(dot(d,u.sun.xyz));
    float t=u.film.z*(2.*PI/38.);
    float2 phase=float2(cos(t),sin(t));
    float2 q=d.xy/max(.087f,h+.041)*3.96+.31*phase;
    float g=fbm(q*1.17+1.07*fbm(q.yx*1.381+.27*phase.yx));
    g=smoothstep(.369,.818,g);
    float3 clear=seasons(float3(.253,.573,1.31),float3(.218,.711,1.049),
        float3(.403,.412,.687),float3(.536,.701,.947),w);
    float3 cloud=seasons(float3(2.46,2.98,3.68),float3(2.43,3.351,3.26),
        float3(3.89,1.86,.788),float3(2.93,2.53,2.711),w);
    float3 sky=mix(clear,cloud,g*g*.63+.37*g);
    sky=mix(sky,cloud*.61,exp(-8.*h)*.76);
    float glare=powr(a,24.)*.68+powr(a,227.)*1.26;
    return sky+u.color.rgb*glare*(.437+.83*w.z);
}
float3 yearMist(float3 c,float3 p,float3 d,float dist,constant Params &u){
    float4 w=u.motion;
    float3 tint=seasons(float3(.412,.568,.917),float3(.368,.712,.798),
        float3(.927,.539,.254),float3(.826,.903,1.06),w);
    float fog=.00019+(.00094+.00092*w.w)*smoothstep(31.,49.,dist);
    return mix(c,tint,1.-exp(-fog*max(0.f,dist-8.)));
}
void yearTint(thread Surface &s,constant Params &u){
    if(s.kind!=30&&s.kind!=31)return;
    float3 c=s.col;
    float4 w=u.motion;
    float v=saturate(s.fabric.y);
    float3 summer=c*float3(.59,.824,.88)+float3(.001,.009,.011);
    float3 amber=mix(mix(float3(.432,.014,.008),float3(.947,.123,.012),saturate(3.*v)),
                     mix(float3(1.,.369,.026),float3(.844,.653,.081),saturate(3.*v-2.)),
                     saturate(3.*v-1.))*(.41+.65*saturate(c.g*2.14));
    if(s.kind==31)amber=mix(amber,float3(.513,.358,.081)*(.37+.77*c.g),.74);
    float3 dry=amber*float3(.46,.631,.86)+float3(.038,.03,.028);
    if(w.x>0.&&w.w>0.){w.w=sq(sq(w.w));w.x=1.-w.w;}
    s.col=seasons(c,summer,amber,dry,w);
    s.kind=1;
}
float3 yearWater(thread const World &w,thread Surface &s,float3 d,constant Params &u,float size,float3 l){
    float4 season=u.motion;
    float3 p=s.p;
    float t=u.film.z*(2.*PI/38.);
    float2 phase=float2(cos(t),sin(t));
    float2 xy=p.xy+float2(26.15,-97.335);
    float2 drift=xy*.52+phase*.41;
    float2 wind=float2(noise(drift),noise(drift.yx*1.414+7.16))-.5;
    // Different wavelength bands meet at a broken angle. A second,
    // travelling noise field bends each band independently. A single pair
    // of sine trains would read like a grid in the reflected clouds.
    float2 curl=xy*2.45+phase*1.7+wind;
    float2 turbulence=float2(noise(curl+1.7),noise(curl.yx+3.116))-.5;
    float2 q=xy+wind*.491+turbulence*.115;
    float gust=fbm(.59*q+.46*phase+wind*.87);
    float2 slope=0.;
    float2 axis=normalize(float2(.32,.91)+.437*wind);
    float2 p1=q,p2=q.yx;
    for(int j=0;j<11;j++){
        float freq=7.11+float(j)*(2.173+.521*float(j));
        float temporal=round(6.048*sqrt(9.81*freq));
        float2 coord=(j%2==0?p1:p2)+float(j)*float2(.1031,.2139);
        float2 k=axis*freq;
        float fade=1.-smoothstep(.85,3.08,s.spread*freq);
        float strength=(.00605-.000266*float(j))*fade;
        float ph=dot(coord,k)-temporal*t;
        slope+=(j%2==0?axis:axis.yx)*strength*cos(ph);
        axis=float2(.483*axis.x-.87561*axis.y,.87561*axis.x+.483*axis.y);
        p1+=turbulence*.00751+wind*.013411;
        p2+=wind.yx*.0437-turbulence*.0097;
    }
    float2 shortWave=float2(noise(q*float2(9.2,17.5)+3.61*phase),
                           noise(q.yx*float2(11.56,9.7)-phase*2.61))-.5;
    slope+=shortWave*(.014+.018*gust);
    float patch=smoothstep(.234,.751,gust);
    slope=(slope*(.11+1.02*patch)+.008*wind)*(1.-.38*season.w);
    float foam=0.;
    for(int k=15;k<23&&w.pole[k].z>0.;k++){
        float4 h=w.pole[k];
        float2 v=p.xy-h.xy;
        float r=length(v),age=h.w;
        float front=r-.72*age;
        float a=exp(-sq(front/(.079+.135*age)))*(1.-smoothstep(.7,1.59,age));
        slope+=v/max(.008f,r)*cos(43.*front)*.124*h.z*a/(1.+2.1*age);
        foam+=h.z*exp(-7.6*age-14.*r)*.49;
    }
    float3 n=safe(float3(-slope,1.));
    float mu=saturate(dot(-d,n));
    float3 r=reflect(d,n);r.z=abs(r.z);
    float ct=sqrt(.4375+.5625*mu*mu);
    float F=.5*(sq((mu-1.3333*ct)/(mu+1.3333*ct))+sq((1.3333*mu-ct)/(1.3333*mu+ct)));
    float3 zenith;
    Surface h;
    bool object=hit(w,p+float3(0,0,.001),r,size*1.84,1u,h,140.);
    float reflectedRange=object?h.dist:999.f;
    if(object){
        zenith=bounce(w,h,r,l,u);
        if(h.kind==1)zenith*=1.16;
        // Wind spreads the angular footprint over a much wider patch of
        // a remote bank than the nearby island. Fade far reflected branches
        // into the cloud field through this extra stretch of moist air.
        float bank=length(xy+(h.p.xy-p.xy));
        float distant=max(smoothstep(8.,23.,h.dist),smoothstep(12.,28.,bank));
        if(distant>0.)zenith=mix(zenith,yearSky(r,u),distant*.901);
    }else zenith=yearSky(r,u);
    float vis=shadow(w,p+float3(0,0,.001),l,138.);
    float3 body=seasons(float3(.004,.036,.082),float3(.004,.099,.131),
                       float3(.031,.039,.076),float3(.043,.073,.138),season);
    body*=.281+(.489+.311*fbm(xy*.221+phase*.36))*vis;
    float3 v=refract(d,n,.7502);
    float depth=10.;
    bool bottom=hit(w,p-float3(0,0,.001),v,size*1.28,1u,h,4.4);
    bool fish=bottom&&(h.kind==23||h.kind==24||h.kind==25);
    if(bottom){
        depth=h.dist;
        float3 tau=fish?float3(1.42,.887,.812):float3(3.54,2.94,2.599);
        float3 trans=exp(-depth*tau);
        float3 axis=-refract(-l,float3(0,0,1),.75);
        float sun=shadow(w,lift(h,axis),axis,135.);
        float2 proj=h.p.xy*3.79+h.p.z*l.xy+phase*.7;
        float caustic=powr(1.-abs(.49-.5*(noise(proj)+noise(proj*1.417+phase.yx))),15.);
        float3 floorColor=h.col*(float3(.41,.568,.82)*u.color.w+
                (.304+.277*caustic)*u.color.rgb*u.sun.w*sun*saturate(dot(h.n,axis)));
        if(fish){
            floorColor+=float3(.82,.905,1.)*powr(saturate(dot(h.n,safe(l-v))),64.)*
                            (h.kind==25?1.17:.26)*sun*u.sun.w;
            floorColor+=h.col*(.23+.27*caustic)*u.color.w;
        }
        body=mix(body,floorColor,trans);
    }
    float3 c=mix(body,zenith,F);
    if(object&&reflectedRange<14.)c=mix(c,zenith,.35*exp(-.142*length(xy))*(1.-float(fish))*(1.-smoothstep(9.,14.,reflectedRange)));
    else c+=zenith*(.016+.018*patch)*smoothstep(.11,.9,depth);
    float spec=powr(saturate(dot(r,l)),1830.);
    float2 lace=xy*float2(87.,137.)+phase*.76;
    float spark=smoothstep(.775,.976,noise(lace+slope*53.))*smoothstep(.65,.93,noise(q*float2(7.3,13.57)+phase));
    float trail=.19+.95*powr(saturate(dot(r,l)),8.);
    c+=(min(4.f,7.63*spec)*u.sun.w+spark*trail*(1.+1.37*patch))*vis*u.color.rgb;
    c=mix(c,float3(.61,.812,.886),saturate(foam));
    return yearMist(c,p,d,s.dist,u);
}
float3 yearPrint(float3 c,constant Params &u){
    float4 w=u.motion;
    c*=seasons(float3(1.07,1.027,.994),float3(1.031,1.035,.976),
               float3(1.046,1.019,1.016),float3(1.009,1.005,1.065),w);
    c*=mix(float3(.879,.974,1.148),float3(1.059,1.,.945),smoothstep(.021,.729,Y(c)));
    c=tone(c);
    c=mix(float3(Y(c)),c,1.078);
    c=mix(c,smoothstep(float3(.0),float3(1.),c),.123);
    c=powr(max(c,float3(.0)),float3(.467));
    return c+float3(.021,.026,.044)*(1.-c);
}
