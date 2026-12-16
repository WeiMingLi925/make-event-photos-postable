'use strict';

// Small, dependency-free port of scripts/fix_photos.py's perspective geometry.
// All warps are evaluated on the original pixels, never on a previous preview.
const Perspective = (() => {
  const signs = [[-1,-1],[1,-1],[1,1],[-1,1]];
  const clamp = (v,max) => Math.max(0,Math.min(max,v));
  const dot = (a,b) => a.reduce((s,v,i) => s + v*b[i],0);
  const diff = (p,q) => p.map((v,i) => v-q[i]);
  const cross = (p,q) => p[0]*q[1]-p[1]*q[0];
  const mul = (a,b) => a.map(row => b[0].map((_,i) => dot(row,b.map(r => r[i]))));
  const avg = points => [0,1].map(i => points.reduce((s,p) => s+p[i],0)/points.length);
  const rectangle = (center,half) => signs.map(s => s.map((v,i) => center[i]+v*half[i]));

  // Gaussian elimination with partial pivoting for the eight homography
  // coefficients and the three-variable translated crop below.
  function solve(rows) {
    const a = rows.map(row => row.slice());
    const n = a.length;
    for (let c=0; c<n; c++) {
      let pivot = c;
      for (let i=c+1; i<n; i++) if (Math.abs(a[i][c])>Math.abs(a[pivot][c])) pivot=i;
      [a[c],a[pivot]]=[a[pivot],a[c]];
      const k=a[c][c];
      if (Math.abs(k)<1e-11) return null;
      for (let j=c;j<=n;j++) a[c][j]/=k;
      for (let i=0;i<n;i++) {
        if (i===c) continue;
        const v=a[i][c];
        for (let j=c;j<=n;j++) a[i][j]-=v*a[c][j];
      }
    }
    return a.map(row=>row[n]);
  }

  function mapQuad(source, target) {
    const rows=[];
    source.forEach(([x,y],i)=>{
      const [u,v]=target[i];
      rows.push([x,y,1,0,0,0,-x*u,-y*u,u], [0,0,0,x,y,1,-x*v,-y*v,v]);
    });
    const h=solve(rows);
    if (!h || !h.every(Number.isFinite)) throw Error('geometry');
    return [h.slice(0,3),h.slice(3,6),[h[6],h[7],1]];
  }
  function project(m,p) {
    const q=[...p,1], z=dot(m[2],q);
    return [dot(m[0],q)/z,dot(m[1],q)/z];
  }
  function unfolded(m,poly) {
    const depths=poly.map(p=>dot(m[2],[...p,1]));
    return depths.every(d=>Math.abs(d)>1e-6 && d*depths[0]>0);
  }

  // The two singular values of a 2×2 matrix follow from these two norms.
  // Only the four corners and center of the marked box are measured.
  function stretch(m,p) {
    const [u,v]=project(m,p), z=dot(m[2],[...p,1]);
    const [a,b]=[0,1].map(i=>(m[0][i]-u*m[2][i])/z);
    const [c,d]=[0,1].map(i=>(m[1][i]-v*m[2][i])/z);
    const s=Math.hypot(a+d,b-c), t=Math.hypot(a-d,b+c);
    return (s+t)/Math.max(Math.abs(s-t),1e-12)-1;
  }

  function faceLimit(src,rect,value,face) {
    const [x,y]=avg(rect);
    const ratios=[1,1.02,1/1.02,1.04,1/1.04,1.06,1/1.06,1.08,1/1.08];
    for (let n=20;n>0;n--) {
      const amount=value*n/20;
      const dst=src.map((p,i)=>p.map((v,j)=>v+amount*(rect[i][j]-v)));
      const base=mapQuad(src,dst);
      if (!face.length) return {matrix:base,amount,gap:null};
      for (const ratio of ratios) {
        const s=Math.sqrt(ratio);
        const matrix=mul([[s,0,x*(1-s)],[0,1/s,y*(1-1/s)],[0,0,1]],base);
        const gap=Math.max(...face.map(p=>stretch(matrix,p)));
        if (gap<=0.04) return {matrix,amount,gap};
      }
    }
    throw Error('face');
  }

  // Keep both the selected screen and any marked face inside a same-aspect
  // crop. If the centered fit fails, test the vertices of the constraints.
  function shiftedCrop(frame,protectedPoints,size) {
    const radius=n=>(Math.abs(n[0])*size[0]+Math.abs(n[1])*size[1])/2;
    const rules=frame.map((p,i)=>{
      const [x,y]=diff(frame[(i+1)%4],p);
      const len=Math.hypot(x,y);
      const normal=[y/len,-x/len];
      return [...normal,radius(normal),dot(normal,p)];
    });
    for (const n of [[1,0],[-1,0],[0,1],[0,-1]]) {
      rules.push([...n,-radius(n),Math.min(...protectedPoints.map(p=>dot(n,p)))]);
    }
    rules.push([0,0,1,1]);
    let best=null;
    for(let i=0;i<rules.length;i++) for(let j=i+1;j<rules.length;j++) for(let k=j+1;k<rules.length;k++) {
      const fit=solve([rules[i],rules[j],rules[k]]);
      if (!fit || fit[2]<0.68 || (best && fit[2]<=best[2])) continue;
      if (rules.every(([x,y,s,b])=>dot([x,y,s],fit)<=b+1e-5)) best=fit;
    }
    if (!best) throw Error('crop');
    return best;
  }

  function correction(width,height,corners,strength,box=null) {
    const size=[width-1,height-1];
    const scale=([x,y])=>[x*size[0]/100,y*size[1]/100];
    const valid=p=>Array.isArray(p) && p.length===2 && p.every(x=>Number.isFinite(x) && x>=0 && x<=100);
    if (!size.every(v=>Number.isInteger(v)&&v>0) || !Number.isFinite(strength) || !(strength>0&&strength<=1) ||
        !Array.isArray(corners) || corners.length!==4 || !corners.every(valid)) throw Error('geometry');
    const src=corners.map(scale), [tl,tr,br,bl]=src;
    const edges=src.map((p,i)=>diff(src[(i+1)%4],p));
    if (!(tl[0]<tr[0] && bl[0]<br[0] && tl[1]<bl[1] && tr[1]<br[1]) ||
        edges.some((e,i)=>cross(e,edges[(i+1)%4])<=0)) throw Error('order');
    const area=src.reduce((s,p,i)=>s+cross(p,src[(i+1)%4]),0)/2;
    if (area<0.01*width*height) throw Error('small');
    const lengths=edges.map(v=>Math.hypot(...v));
    const rect=rectangle(avg(src),[0,1].map(i=>(lengths[i]+lengths[i+2])/4));
    let face=[];
    if (box) {
      if (!Array.isArray(box) || box.length!==2) throw Error('box');
      const [a,b]=box;
      if (!valid(a)||!valid(b)||a[0]>=b[0]||a[1]>=b[1]) throw Error('box');
      face=[a,[b[0],a[1]],b,[a[0],b[1]],avg(box)].map(scale);
    }
    const {matrix,amount,gap}=faceLimit(src,rect,strength,face);
    const mid=size.map(x=>x/2), frame=rectangle(mid,mid);
    if (!unfolded(matrix,frame)) throw Error('crop');
    const output=frame.map(p=>project(matrix,p));
    const inverse=mapQuad(output,frame);
    let center=project(matrix,mid), low=0, high=1;
    const bounds=scale=>rectangle(center,mid.map(x=>x*scale));
    for (let i=0;i<24;i++) {
      const t=(low+high)/2, crop=bounds(t);
      if (unfolded(inverse,crop)&&crop.every(p=>project(inverse,p).every((v,j)=>v>=0 && v<=size[j]))) low=t;
      else high=t;
    }
    const keep=[...src,...face].map(p=>project(matrix,p));
    if (low<0.68 || keep.some(p=>p.some((v,j)=>Math.abs(v-center[j])>(mid[j]+2)*low))) {
      const [x,y,t]=shiftedCrop(output,keep,size);
      center=[x,y]; low=t;
    }
    const target=bounds(low);
    const back=mapQuad(frame,target.map(p=>project(inverse,p)));
    if (!unfolded(back,frame)) throw Error('crop');
    const tilt=(p,q)=>Math.abs(Math.atan2(q[1]-p[1],q[0]-p[0])*180/Math.PI);
    return {back,amount,gap,scale:low,before:tilt(tl,tr),after:tilt(keep[0],keep[1])};
  }

  // Inverse sampling with bilinear interpolation for a responsive preview.
  // Python's final export uses OpenCV Lanczos resampling at source resolution.
  function render(input,output,back) {
    const {width:w,height:h,data:src}=input, dst=output.data;
    const [[a,b,c],[d,e,f],[g,k,l]]=back;
    for (let y=0,j=0;y<h;y++) {
      const u=b*y+c,v=e*y+f,z=k*y+l;
      for (let x=0;x<w;x++,j+=4) {
        const inv=1/(g*x+z);
        const px=clamp((a*x+u)*inv,w-1),py=clamp((d*x+v)*inv,h-1);
        const left=Math.floor(px),top=Math.floor(py);
        const r=left<w-1?4:0,s=top<h-1?w*4:0,dx=px-left,dy=py-top;
        for(let i=0;i<3;i++) {
          const t=(top*w+left)*4+i;
          dst[j+i]=(1-dy)*((1-dx)*src[t]+dx*src[t+r])+dy*((1-dx)*src[t+s]+dx*src[t+s+r]);
        }
        dst[j+3]=255;
      }
    }
  }

  function plan(file,corners,strength,box) {
    if (typeof file!=='string' || !/^[^.\\/:\x00-\x1f][^\\/:\x00-\x1f]*\.(jpe?g|png)$/i.test(file)) throw Error('name');
    const settings={perspective:corners.flat(),perspective_strength:strength,keep_color:true,no_faces:true};
    if (box) settings.preserve_face=[box.flat()];
    return JSON.stringify({[file]:settings},null,2)+'\n';
  }
  return {correction,render,project,plan};
})();
if (typeof module !== 'undefined') module.exports=Perspective;
