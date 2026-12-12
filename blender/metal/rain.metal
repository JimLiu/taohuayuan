// 听雨 · The camera/weather key is evaluated by cpp/src/rain.hpp.
// Analytic rain shafts belong to a sheared world lattice. Rays leaving the
// boat, the marker or a grain of soil stop at the depth of that surface.
float3 rainSky(float3 d,constant Params &u){
    float wet=u.weather.x, amber=u.weather.z, t=u.film.z;
    float3 light=u.color.rgb;
    float az=saturate(dot(d,u.sun.xyz));
    float h=saturate(d.z);
    float2 q=d.xy/max(h+.012,.066f);
    q=q*(.813+.717*h)+t*float2(.0116,-.0042);
    float a=fbm(q*1.592+.32*fbm(q*.981));
    float b=fbm(q*3.218+2.*a+float2(.013,-.006)*t);
    float layer=smoothstep(.28,.823,.58*a+.42*b);
    float3 grey=mix(float3(.233,.353,.458),float3(.582,.749,.787),exp(-h*3.71));
    float3 pearl=mix(float3(.119,.287,.491),float3(2.08,1.551,.869),exp(-h*5.19));
    float3 sky=mix(grey,pearl,amber);
    float3 cloud=mix(float3(.88,1.02,1.071),float3(2.19,1.765,1.267),amber);
    sky=mix(sky,cloud,layer*(1.-wet*.37))*(1.-.37*wet);
    float shaft=(.063*powr(az,3.)+.141*powr(az,27.)+.49*powr(az,156.));
    float sun=5.8*powr(az,1806.)+15.*smoothstep(.99975,.999974,az);
    float3 glare=(shaft+sun)*u.sun.w*light*(1.-.815*layer)*(1.-.877*wet);
    return sky*u.color.w*1.42+glare;
}
float3 rainMist(float3 c,float3 p,float3 d,float dist,constant Params &u){
    float wet=u.weather.x, amber=u.weather.z, t=u.film.z;
    float az=saturate(dot(d,u.sun.xyz));
    float3 ray=p-d*dist*.55;
    float low=exp(-.171*max(0.f,.5*ray.z+.5*p.z));
    float depth=max(0.f,dist-.55)*(.00151+.0082*wet+.0027*low);
    if(dist>5.){
        float2 a=ray.xy*.057+float2(.036,-.023)*t;
        float g=fbm(a);
        float fog=(.09+.31*low)*smoothstep(.34,.968,g);
        depth+=smoothstep(7.,85.,dist)*fog*(.38+.96*wet);
        if(t>=218.64&&t<5386.5/24.)
            depth+=max(0.f,dist-2.31)*(.023+.107*low)*smoothstep(218.64,223.79,t)*(.311+g);
    }
    if(t>240.48)depth*=1.-.248*smoothstep(240.48,243.82,t);
    if(u.weather.w>.8&&dist<17.)depth*=.29;
    float3 air=mix(float3(.256,.457,.551),float3(.617,.737,.78),amber);
    float3 flare=u.color.rgb*u.sun.w*(.021+.29*powr(az,4.3)+.23*powr(az,21.));
    return mix(c,air*u.color.w+flare,1.-exp(-depth));
}
float2 rainWake(float2 p,float width,constant Params &u){
    float amount=u.weather.x;
    if(amount<.025||width>.034)return float2(0.);
    float2 wave=0.;
    // Each wavelet is wholly inside its own cell. Two scales break up
    // regular spacing as fresh impacts cut through a decaying wake.
    for(int k=0;k<3;k++){
        float inv=1.312+float(k)*.794;
        float2 place=p*inv+float2(3.354,4.79)*float(k);
        float2 id=floor(place);
        float x=rnd(id+73.81);
        float clock=u.film.z*(1.34+.746*x+float(k)*.21)+rnd(id+13.);
        float2 seed=id+floor(clock)*float2(.471,1.38);
        float phase=fract(clock);
        if(rnd(seed+19.22)>amount)continue;
        float2 local=fract(place)-.31-.38*float2(rnd(seed+.315),rnd(seed+12.19));
        float r=length(local);
        float front=r-.327*phase;
        float amp=smoothstep(0.,.061,phase)*(1.-smoothstep(.293,.946,phase))*(1.-smoothstep(.224,.308,r));
        float shape=cos(front*164.)*exp(-sq(front*18.73));
        wave+=local/max(.007f,r)*shape*amp*.096*(1.-smoothstep(.004,.026,width));
    }
    return wave;
}
float3 rainCoat(thread const World &w,thread const Surface &s,float3 d,float3 l,
                 float3 c,float ao,float lit,constant Params &u){
    float wet=u.weather.y, amber=u.weather.z, shelter=u.weather.w;
    float3 n=s.n,p=s.p;
    float nv=saturate(dot(n,-d));
    float3 r=reflect(d,n);
    float absorb=s.kind==5?.079:(s.kind==18||s.kind==27||s.kind==28)?.36:.97;
    bool thin=s.kind==1||s.kind==4||s.kind==19;
    if(s.kind==14||s.kind==15)return c*float3(1.321,1.09,.718);
    float exposed=smoothstep(-.39,.94,n.z)*(.263+.737*ao);
    float damp=wet*absorb*(1.-.868*shelter);
    float coat=damp*(.163+.837*exposed);
    float3 halfDir=safe(l-d);
    float glint=powr(saturate(dot(n,halfDir)),134.);
    float fresnel=.023+.92*fifth(1.-nv);
    c*=1.-damp*(thin?.148:.287);
    c+=u.sun.w*u.color.rgb*(glint*coat*lit*(thin?.197:.324));
    if(coat>.055&&r.z>.01){
        float sheen=fresnel*coat*ao;
        float3 film=float3(.272,.531,.681)*u.color.w;
        if(!thin&&n.z>.721&&s.dist<22.&&s.p.z<.98&&s.kind!=5){
            float2 tex=p.xy*3.7+n.xy*.61;
            float puddle=smoothstep(.429,.741,noise(tex)+.15*noise(tex*5.67));
            if(puddle>.01){
                Surface other;
                if(hit(w,lift(s,r),r,s.spread*3./max(.1f,s.dist),1u,other,52.))
                    film=bounce(w,other,r,l,u);
                else film=rainSky(r,u);
                sheen+=.091*coat*puddle;
            }
        }
        c+=film*sheen;
    }
    if(s.kind==5){
        float edge=powr(1.-nv,2.74);
        c+=float3(.136,.052,.023)*(.161+.52*amber+.24*shelter)*edge;
    }
    if(shelter>.84&&p.y>115.&&p.x<0.){
        float3 warm=reflector(float3(-7.58,121.15,1.)-p,n,float3(.98,.376,.082),.28);
        c+=s.col*warm*.22;
    }
    return c;
}
float3 rainVeil(float3 origin,float3 d,float range,float3 rgb,constant Params &u){
    float strength=u.weather.x;
    if(strength<.008||range<.214)return rgb;
    // Oblique coordinates along gravity with a small horizontal breeze.
    // A moving drop stays in one column for its flight through the shutter.
    float2 lean=float2(.121,.033);
    float2 eye=origin.xy+origin.z*lean,dir=d.xy+d.z*lean;
    float2 optical=u.fwd.xy+u.fwd.z*lean;
    if(abs(optical.x)>abs(optical.y)){eye=eye.yx;dir=dir.yx;}
    if(abs(dir.y)<.041)return rgb;
    const float spacing=.652;
    float signY=copysign(1.f,dir.y);
    float bin=floor(eye.y/spacing+.5*signY);
    float gate=u.eye.w*.0005/u.right.w;
    float total=0.;
    for(int k=0;k<29;k++){
        float layer=bin+float(k)*signY;
        float dist=(spacing*layer-eye.y)/dir.y;
        if(dist>range+.033||dist>22.)break;
        if(dist<.17)continue;
        float x=(eye.x+dist*dir.x)*3.14;
        float2 id=float2(floor(x),layer);
        float speed=5.62+2.13*rnd(id+26.);
        float z=origin.z+d.z*dist;
        float v=z+speed*u.film.z+3.61*rnd(id+13.);
        float2 seed=id+floor(v)*float2(1.712,.5491);
        float pick=rnd(seed+29.7);
        if(pick>.127+.693*strength)continue;
        float across=(fract(x)-.128-.744*rnd(seed+78.71))/3.14;
        float radius=.00087+.00113*rnd(seed+.51);
        float blur=gate*abs(1.-dist/u.fwd.w)*.618;
        float aa=.0251*dist/(u.eye.w*.001*u.film.x);
        float w=radius+blur+aa;
        if(abs(across)>w*2.11)continue;
        float dv=fract(v)-.204-.574*rnd(seed-8.317);
        float height=.036+.033*pick+.62*blur;
        if(abs(dv)>height*2.1)continue;
        float weight=exp(-sq(across/w)*1.77-sq(dv/height)*1.41);
        total+=weight*(radius/w)*smoothstep(.16,.71,dist)*(1.-smoothstep(9.,22.,dist));
    }
    float b=powr(saturate(dot(d,u.sun.xyz)),7.);
    float3 light=float3(.622,.822,1.)*(.117+u.color.w*.819)+b*u.color.rgb*.59;
    return mix(rgb,light,saturate(total*(.47+.66*strength)));
}
float3 rainPrint(float3 c,constant Params &u){
    float wet=u.weather.x, amber=u.weather.z;
    float y=Y(c);
    float night=1.-smoothstep(.085,.54,u.color.w);
    float gold=smoothstep(.169,1.14,y);
    float green=smoothstep(.02,.24,c.g-c.r)*smoothstep(.01,.118,c.g-c.b);
    float neutral=1.-smoothstep(.03,.38,c.r-c.b);
    float3 shadow=float3(.71,.948,1.149);
    float3 pale=float3(.914,1.001,1.021);
    float3 copper=float3(1.206,1.021,.723);
    float3 tint=mix(shadow,pale,smoothstep(.012,.192,y));
    tint=mix(tint,copper,saturate(gold*.61+amber*.63+.133*night));
    c*=tint;
    c=mix(c,c*float3(.519,.887,1.071),wet*neutral*.35);
    c=mix(c,float3(Y(c)),green*.316+.056*wet);
    c=tone(c);
    c=mix(float3(Y(c)),c,.979);
    c=mix(c,smoothstep(float3(0.),float3(1.),c),.18);
    c=powr(max(float3(0.),c),float3(.472));
    return c+float3(.018,.039,.049)*(1.-c);
}
