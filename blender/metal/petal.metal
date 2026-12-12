// 绮春 · A soft sky dome, wide warm source and honey-coloured bounce.
// Coordinates, focus, shutter, framing and object motion come from Blender.
float3 springSky(float3 d,constant Params &u) {
    float alt=saturate(d.z);
    float elev=smoothstep(.015,.49,alt);
    float3 c=mix(float3(1.84,1.28,.69),float3(.32,1.04,1.51),elev);
    float2 wind=d.xy/max(.09f,d.z+.064)+float2(.005*u.film.z,.3);
    float cloud=smoothstep(.52,.846,fbm(wind*.67))*smoothstep(.09,.26,alt);
    float sun=saturate(dot(d,u.sun.xyz));
    c=mix(c,float3(2.24,2.07,1.81),cloud*.89);
    float day=smoothstep(.055,.377,u.color.w);
    return c*day*(.76+.19*u.color.w) + float3(.026,.053,.119)*(1.-day)
           +u.color.rgb*(u.sun.w*(.27*powr(sun,15.)+2.7*powr(sun,428.)));
}

float3 springMist(float3 c,float3 p,float3 d,float dist,constant Params &u) {
    float rainy=saturate(1.-u.sun.w*.217);
    float fog=max(0.f,dist-3.)*(.0035+.007*rainy)*(.18+.82*smoothstep(11.,89.,dist));
    float3 pale=mix(float3(.389,.924,1.16),float3(1.34,1.15,.88),smoothstep(92.,479.,dist));
    pale*=u.color.w*1.34;
    float washed=saturate(dot(d,u.sun.xyz));
    pale+=u.color.rgb*u.sun.w*(.018+.076*powr(washed,3.));
    if(u.film.z>218.64 && u.film.z<5386.5/24. && p.y<10.){
        float t=smoothstep(218.69,224.2,u.film.z);
        fog+=t*.101*max(0.f,dist-1.2)*(.34+1.18*fbm((p.xy-.36*d.xy*dist)*.077+float2(-.113,.041)*u.film.z));
    }
    return mix(pale,c,exp(-fog));
}

float3 springShade(thread const World &w,thread Surface &s,float3 d,constant Params &u,float3 l,float2 xi){
    float3 p=s.p;
    float3 c=max(s.col,.0002f);
    float3 n=s.n;
    int k=s.kind;
    bool skin=k==5;
    bool leaf=k==1||k==4;
    float3 sun=u.color.rgb*u.sun.w;
    float day=smoothstep(.04,.46,u.color.w);
    float nv=saturate(-dot(d,n));
    float nl=dot(n,l);
    if(k==3||k==19){
        float3 teal=k==3?float3(.054,.418,.483):mix(float3(.042,.346,.322),c,.094);
        float roll=.78+.122*n.z+.171*nl+.072*sin(.19*p.z+.042*p.x);
        return springMist(teal*roll*u.color.w*1.43,p,d,s.dist,u);
    }
    if(k==4)c*=.69+.29*smoothstep(.0,.32,s.local.z);
    if(k==8||k==17){
        float2 a=s.fabric;
        if(dot(a,a)<1.e-10)a=s.local.xy+s.local.z*float2(.427,.791);
        float weave=sin(1637.*a.x)*cos(1460.*a.y);
        c*=1.+(.098*weave+.078*(noise(a*239.)-.5))*(1.-smoothstep(.00027,.0024,s.spread));
    }
    if(k==7){
        float2 a=s.local.xy+s.local.z*float2(.19,.038);
        c*=.96+.09*noise(a*float2(16.,142.)+noise(a*8.)*1.8);
    }
    if(k==18||k==26||k==23||k==24){
        // The small animals retain their original vertex markings.
        c=powr(c,float3(.81))*(k==18?1.36:1.11);
    }
    float3 primary=skin?p+n*.00139+l*.00064:(k==8||k==1||k==17)?p+n*.00118+l*.00059:lift(s,l);
    float lit=(nl>-.12||leaf||skin)?shadow(w,primary,l,240.):0.;
    float3 tangent=safe(float3(-.62,-.53,.46));
    float3 incident=sun*.263;
    float dn=saturate((nl+.102)/1.102);
    if(leaf)dn=.036+.805*saturate(nl)+.118*saturate(-nl);
    float3 light=dn*incident*lit;
    float3 sky=mix(float3(.35,.232,.198),float3(.98,1.133,1.31),.5+.5*n.z)*u.color.w;
    float2 ab=circle(xi);
    float3 ray=frame3(n,ab,sqrt(saturate(1.-xi.x)));
    Surface q;
    bool covered=hit(w,lift(s,ray),ray,.009,1u,q,9.);
    float ao=covered?smoothstep(.002,skin?.152:leaf?.52:1.12,q.dist):1.;
    // An extra short bounce helps retain coloured occlusion under roof tiles
    // and under the brim, while a wide fill keeps eyes and cheeks readable.
    float3 fill=sky*(.126+.804*ao);
    if(covered){
        float3 secondary=min(float3(1.78),bounce(w,q,ray,l,u));
        fill=mix(fill,secondary,.41-.187*smoothstep(.1,8.9,q.dist));
    }
    if(abs(p.x)<6.4 && p.y>39. && p.y<66. && p.z<9.)
        fill*=.32;
    if(p.x< -90.)fill*=.61;
    float3 local=lighting(s,u,d);
    light+=fill+local*(.45+.55*ao);
    float3 result=float3(0.);
    if(skin){
        light+=u.color.w*float3(.91,.61,.483)*(.19+.31*saturate(dot(n,tangent)))*(.36+.64*ao);
        c*=float3(1.016,.986,.963);
    }
    float3 H=safe(l-d);
    float edge=powr(1.-nv,3.);
    float shine=powr(saturate(dot(n,H)),mix(160.,11.,s.r));
    result+=lit*incident*shine*(.061+.463*sq(1.-s.r));
    float facing=saturate(dot(n,safe(float3(-.71,.49,.69))));
    float rim=.03+.263*saturate(nl+.09)+.29*facing;
    result+=float3(1.16,.784,.393)*rim*day*edge*(.18+.82*ao);
    if(k==8||k==17||k==10||k==18||skin||k==5||k==26){
        // Golden reflection on the contours and a much softer skylight
        // through the opening on the stream side of the courtyard.
        float3 source=safe(float3(-.68,-.51,.71));
        float lift=powr(saturate(dot(n,safe(source-d))),skin?56.f:19.f);
        light+=float3(.937,.95,1.07)*(.194*day*saturate(dot(n,source)))*(.42+.58*ao);
        result+=float3(1.,.86,.67)*(.055*lift+.27*facing*sq(1.-nv))*day*(.28+.72*ao);
    }
    if(abs(p.x+7.8)<.32&&abs(p.y-120.09)<.35&&p.z<.25&&u.color.w<.29){
        float3 patch=float3(-7.858,119.98,.135)-p;
        light+=reflector(patch,n,float3(.38,.64,1.04)*.014,.012);
        result+=.14*day+.173*powr(saturate(dot(n,safe(safe(patch)-d))),59.)*float3(.59,.78,1.0);
    }
    if(k==6||k==25||k==11||k==12||s.r<.24){
        float3 r=reflect(d,n);
        float sparkle=powr(saturate(dot(n,safe(tangent-d))),k==25?196.f:102.f);
        float3 window=min(float3(1.28),air(r,u))*(.3+.7*smoothstep(-.1,.54,r.z));
        result+=window*(.028+.251*edge)*(1.-s.r);
        result+=sparkle*(k==25?.87:.16)*float3(1.,.941,.799)*day;
    }
    if(k==27||k==22){
        return springMist(mix(float3(.15,.64,.83)*u.color.w,air(reflect(d,n),u),.31+.53*edge)
               +sun*powr(saturate(dot(n,H)),103.)*.86,p,d,s.dist,u);
    }
    if(k==20||k==21){
        float3 ripple=mix(float3(.037,.464,.591),float3(1.03,1.22,1.33),
                 k==21?.89:smoothstep(.17,.85,noise(.035*p.z+float2(p.x*24.,p.z*31.+u.film.z*9.))));
        return springMist(ripple*(.5+.75*u.color.w),p,d,s.dist,u);
    }
    result+=c*light+emit(s,c,u);
    return springMist(result,p,d,s.dist,u);
}

float3 springWater(float3 pond,float3 sky,float3 p,float3 n,float depth,float angle,float fresnel,
                   float lit,float foam,float shine,constant Params &u){
    float t=u.film.z;
    float2 uv=p.xy+float2(.004,.12)*t;
    float2 warp=uv*float2(1.27,6.5)+.23*noise(uv+float2(.07*t));
    float caustic=noise(warp*.64+float2(t*.19,-t*.17));
    float3 blue=p.y<55.?float3(.038,.486,.717):float3(.061,.508,.54);
    float3 water=blue*(u.color.w*1.13+lit*.081*u.sun.w*u.color.rgb)*(.822+.253*noise(uv*.4));
    float pale=(1.-smoothstep(.037,.207,depth));
    // Compensate the warm wavelengths attenuated by the first transmission
    // pass. Keep schools visible through the surface, especially at noon.
    float3 shallows=pond*float3(1.16,1.23,1.42)*exp(float3(1.7,.59,.72)*min(.73f,depth));
    water=mix(water,shallows,.95*exp(-1.35*depth));
    water+=float3(1.42,1.31,1.18)*(.19*pale+.74*smoothstep(.884,.997,caustic))*u.color.w;
    float ratio=.056+.59*fresnel+.141*sq(1.-angle);
    float3 c=mix(water,sky,ratio)+u.sun.w*u.color.rgb*min(2.4f,shine*4.24)*lit;
    c+=float3(.78,.903,1.)*smoothstep(.788,.95,caustic)*(.13+.61*lit)*u.color.w;
    return mix(c,float3(1.47,1.47,1.43)*u.color.w,min(.89f,foam*1.39));
}

float3 springPrint(float3 c){
    float3 linear=max(float3(0.),c-float3(.006,.005,.004));
    float3 r=1.-exp(-linear*1.286);
    r*=.841+.159*smoothstep(float3(.013),float3(.4),linear);
    float light=dot(r,float3(.2126,.7152,.0722));
    r=mix(float3(light),r,1.093-.117*smoothstep(.68,1.05,light));
    r*=mix(float3(.913,.992,1.079),float3(1.052,1.,.952),smoothstep(.014,.62,light));
    float3 mist=float3(.049,.038,.058);
    return powr(saturate(r),float3(.454))*(1.-mist)+mist;
}
