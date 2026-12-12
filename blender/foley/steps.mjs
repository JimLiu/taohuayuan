// A quiet, two-part ground contact beneath the recorded rustle of dry stems.
// Render in memory at the mix rate. Each strike has its own dirt response.
export function hoof(seed, hz) {
  let state = (Math.imul(seed+1,1597334677) ^ 0x91bf95e) >>> 0;
  function random(){
    state ^= state << 13;
    state ^= state >>> 17;
    state ^= state << 5;
    return (state >>> 0)/4294967296;
  }
  const data = new Float32Array(Math.round(hz*.264));
  function strike(start, length, low, high, gain, release){
    const a = 1-Math.exp(-2*Math.PI*low/hz);
    const b = 1-Math.exp(-2*Math.PI*high/hz);
    let l = 0, h = 0;
    for(let i=0,k=Math.round(start*hz);k<data.length && i<length*hz;i++,k++){
      const x = random()*2-1;
      h += (x-h)*b;
      l += (h-l)*a;
      const t = i/hz;
      data[k] += gain*(h-l)*Math.min(1,t/.0017)*Math.exp(-release*t);
    }
  }
  const size = .8+.29*random();
  // Mud and gravel don't sustain pitched notes. Two short contacts, then
  // slower compression at the fetlock and a scattering of loose particles.
  strike(.003,.2,62,159*size,1.46,32);
  strike(.002,.07,285,792*size,.276,86);
  strike(.013+.007*random(),.121,145,644*size,.267,47);
  strike(.029,.202,49,158*size,.65,26);
  for(let i=0;i<7;i++) {
    const t=.021+.086*random();
    strike(t,.034,720,1570+2300*random(),(.006+.018*random())*(1.08-7*t),135);
  }
  let max=1e-4;
  for(const v of data) max=Math.max(Math.abs(v),max);
  const stereo = new Float32Array(data.length*2);
  for(let i=0;i<data.length;i++) stereo[i*2]=stereo[i*2+1]=.73*data[i]/max;
  return stereo;
}
