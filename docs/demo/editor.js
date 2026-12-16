'use strict';

const sampleCorners=[[57.6,44],[89,36.6],[89.6,48.6],[57.9,52.8]];
const defaultCorners=[[18,23],[82,23],[82,73],[18,73]];
const source=byId('source'), output=byId('output'), work=byId('work');
const handles=byId('handles'), slider=byId('amount');
const guide=byId('guide').textContent;
const errors={
  order:word('Mark the corners clockwise from top left. Check that the lines do not cross.','從左上開始，順時針對齊四個角。框線不能交叉。'),
  small:word('Choose a larger rectangle. The screen must cover at least 1% of the photo.','請選較大的方框，至少要占畫面的 1%。'),
  crop:word('This would crop out part of the marked area or too much of the frame. Lower the strength.','這個角度會切掉標記區域或太多畫面。請降低校正強度。'),
  geometry:word('Check the four corners and try a lower strength.','請檢查四角或降低校正強度。'),
  face:word('This would stretch the marked face. Try a lower strength.','標記的人臉可能拉伸過多。請降低強度。'),
  box:word('Place A above and to the left of B to frame the face.','請把 A 放在 B 的左上方，框住人臉。'),
  name:word('Use a plain JPEG or PNG filename to save a Python plan.','請先將照片改為一般的 JPEG 或 PNG 檔名，再儲存設定。'),
  size:word('Choose a file no larger than 24 MiB.','請選 24 MiB 以內的照片。'),
  pixels:word('Use a photo up to 32 megapixels, at least 64 px per side, with a ratio up to 6:1.','請用 3,200 萬像素以內、各邊至少 64 像素，長寬比不超過 6:1 的照片。'),
  format:word('Choose a still JPEG or PNG. Convert HEIC to JPEG first.','請選靜態 JPEG 或 PNG。HEIC 請先轉為 JPEG。'),
  read:word('Could not read this image. Choose a JPEG or PNG from your device or use the online sample.','無法讀取這張圖片。請選裝置中的 JPEG、PNG，或在網站上開啟範例。'),
  save:word('Could not export this photo. Try a smaller copy.','無法匯出，請試試較小的圖片副本。')
};
let generation=0,revision=0,current=null,points=[],face=null,selected=0;
let preview=null,active=false,busy=false,tick=0;
const strength=()=>Number(slider.value)/100;
const controls=()=>face?[...points,...face]:points;
const percent=v=>Math.round(Math.max(0,Math.min(100,v))*1000)/1000;
const labelFor=i=>['1','2','3','4','A','B'][i];

function error(text) {
  byId('file-error').hidden=!text;
  byId('file-error').textContent=text||'';
}
function availability() {
  for (const key of ['plan','save']) byId(key).disabled=!active||busy;
  for (const key of ['face','reset','amount']) byId(key).disabled=!current;
}
function fit() {
  if (!current) return;
  const mat=byId('drop');
  const padding=2*parseFloat(getComputedStyle(mat).paddingLeft);
  const scale=Math.min((mat.clientWidth-padding)/source.width,(mat.clientHeight-padding)/source.height);
  for (const el of [work,output]) {
    el.style.width=Math.max(1,source.width*scale)+'px';
    el.style.height=Math.max(1,source.height*scale)+'px';
  }
}
function positionHandles() {
  const coords=controls();
  [...handles.children].forEach((el,i)=>{
    const [x,y]=coords[i];
    el.style.left=x+'%';
    el.style.top=y+'%';
    el.classList.toggle('selected',i===selected);
    el.setAttribute('aria-pressed',String(i===selected));
    el.setAttribute('aria-label',word('Point ','定位點 ')+labelFor(i)+', x '+x.toFixed(1)+'%, y '+y.toFixed(1)+'%');
  });
  byId('screen').setAttribute('points',points.map(p=>p.join(',')).join(' '));
  const rect=byId('face-box');
  rect.toggleAttribute('hidden',!face);
  if (face) {
    for(const [i,axis] of ['x','y'].entries()) {
      rect.setAttribute(axis,Math.min(face[0][i],face[1][i]));
      rect.setAttribute(i?'height':'width',Math.abs(face[1][i]-face[0][i]));
    }
  }
}
function select(i) { selected=i; positionHandles(); }
function moveTo(x,y) {
  const p=controls()[selected];
  if (!p) return;
  p[0]=percent(x);p[1]=percent(y);
  positionHandles();
  schedulePreview();
}
function coords(e) {
  const b=work.getBoundingClientRect();
  return [100*(e.clientX-b.left)/b.width,100*(e.clientY-b.top)/b.height];
}
function buildHandles() {
  handles.replaceChildren();
  controls().forEach((p,i)=>{
    const button=document.createElement('button');
    button.type='button';
    button.className='anchor'+(i>=4?' face-dot':'');
    button.textContent=labelFor(i);
    let drag=null;
    button.addEventListener('pointerdown',e=>{
      if(e.button!==0 || !e.isPrimary) return;
      select(i);
      button.setPointerCapture(e.pointerId);
      const [x,y]=coords(e);
      drag={id:e.pointerId,x:p[0]-x,y:p[1]-y};
    });
    button.addEventListener('pointermove',e=>{
      if(!drag || drag.id!==e.pointerId || !button.hasPointerCapture(e.pointerId)) return;
      const [x,y]=coords(e);
      moveTo(x+drag.x,y+drag.y);
    });
    button.onlostpointercapture=()=>{drag=null;};
    button.onclick=()=>select(i);
    button.onkeydown=e=>{
      const arrow={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowDown:[0,1],ArrowUp:[0,-1]}[e.key];
      if (!arrow) return;
      e.preventDefault();
      select(i);
      const step=e.shiftKey?1:0.1;
      moveTo(p[0]+step*arrow[0],p[1]+step*arrow[1]);
    };
    handles.append(button);
  });
  positionHandles();
  byId('face').setAttribute('aria-pressed',String(Boolean(face)));
  byId('face').textContent=face ? word('Remove face box','移除人臉框') : word('+ Protect a face','＋ 框選要保護的臉');
  byId('guide').textContent=face ? word('Place A at the top left of the face and B at the bottom right. Only this box is checked.',
    '把 A 移到臉的左上方，B 移到右下方。只有這個範圍會受保護。') : guide;
}
work.onclick=e=>{
  if(current && e.target===work) moveTo(...coords(e));
};
function schedulePreview() {
  revision++;
  active=false;
  byId('download-note').hidden=true;
  availability();
  if (!tick) tick=requestAnimationFrame(update);
}
function update() {
  tick=0;
  if (!current) return;
  const status=byId('notice');
  byId('amount-value').textContent=slider.value+'%';
  try {
    const p=Perspective.correction(source.width,source.height,points,strength(),face);
    const ctx=output.getContext('2d',{alpha:false});
    const next=ctx.createImageData(source.width,source.height);
    Perspective.render(preview,next,p.back);
    ctx.putImageData(next,0,0);
    status.hidden=true;
    status.textContent='';
    output.hidden=false;
    byId('degrees').textContent=p.before.toFixed(1)+'° → '+p.after.toFixed(1)+'°';
    byId('metric').textContent=face ?
      word('Applied ','實際強度 ')+(100*p.amount).toFixed(1)+word('%. Largest scale difference across five points: ','%。五點最大方向縮放比例差 ')+(100*p.gap).toFixed(2)+word('%.','%。') :
      word('Angles measure the top edge against level. Lower the strength if a person looks stretched.','數字代表頂邊偏離水平的角度。人物看起來不自然時，請降低強度。');
    const unmarked=!current.sample && points.every((p,i)=>p.every((v,j)=>v===defaultCorners[i][j]));
    if(unmarked) byId('metric').textContent=word('Position the four handles on your screen to start.','請先把原圖的四個定位點對準投影四角。');
    active=!unmarked;
  } catch(e) {
    status.textContent=errors[e.message]||errors.geometry;
    status.hidden=false;
    output.hidden=true;
    byId('degrees').textContent='';
    byId('metric').textContent=word('Adjust the points to enable saving.','調整定位點後才能儲存。');
    active=false;
  }
  availability();
}
function reset() {
  if(!current) return;
  points=(current.sample?sampleCorners:defaultCorners).map(p=>p.slice());
  face=null;selected=0;
  slider.value=50;
  buildHandles();
  schedulePreview();
}
byId('reset').onclick=reset;
slider.oninput=schedulePreview;
byId('face').onclick=()=>{
  face=face?null:(current.sample?[[32,64],[40,78]]:[[40,36],[56,58]]);
  selected=face?4:0;
  buildHandles();
  schedulePreview();
};

function scaled(image,max) {
  const canvas=document.createElement('canvas');
  const w=image.naturalWidth||image.width,h=image.naturalHeight||image.height;
  const ratio=Math.min(1,max/Math.max(w,h));
  canvas.width=Math.round(w*ratio);
  canvas.height=Math.round(h*ratio);
  const ctx=canvas.getContext('2d',{alpha:false});
  ctx.fillStyle='#fff';
  ctx.fillRect(0,0,canvas.width,canvas.height);
  ctx.imageSmoothingQuality='high';
  ctx.drawImage(image,0,0,canvas.width,canvas.height);
  return canvas;
}

async function openImage(file) {
  const seq=++generation;
  let url=null;
  error('');
  try {
    let area;
    if(file) {
      if (file.size > 24*1024*1024) throw Error('size');
      area=checkPhoto(await file.slice(0,1024*1024).arrayBuffer(),file.name,file.size);
      if(seq!==generation)return;
      url=URL.createObjectURL(file);
    }
    const img=new Image();
    img.src=url || 'demo/corner-seat.jpg';
    await img.decode();
    if (seq!==generation) return;
    if (file && img.naturalWidth*img.naturalHeight!==area) throw Error('pixels');
    const master=scaled(img,2560);
    const small=scaled(master,1080);
    const pixels=small.getContext('2d').getImageData(0,0,small.width,small.height);
    if(seq!==generation)return;
    current={sample:!file,name:file?file.name:'corner-seat.jpg',master};
    preview=pixels;
    source.width=output.width=small.width;
    source.height=output.height=small.height;
    source.getContext('2d').drawImage(small,0,0);
    byId('filename').textContent=file?file.name:word('Sample · corner-seat.jpg','範例 · corner-seat.jpg');
    byId('quality').textContent=word('JPEG copy','JPEG 副本')+' · '+master.width+' × '+master.height;
    error('');
    fit();
    reset();
  } catch(e) {
    if(seq===generation)error((errors[e.message]||errors.read)+(current?word(' The previous photo is still open.',' 目前仍顯示上一張照片。'):''));
  } finally {
    if(url) URL.revokeObjectURL(url);
  }
}
const picker=byId('local-photo');
byId('choose').onclick=()=>picker.click();
picker.onchange=()=>{const file=picker.files[0];picker.value='';if(file)openImage(file);};
byId('example').onclick=()=>openImage(null);
const drop=byId('drop');
window.addEventListener('dragover',e=>e.preventDefault());
window.addEventListener('drop',e=>e.preventDefault());
drop.ondragover=e=>{e.preventDefault();drop.classList.add('hover');};
drop.ondragleave=()=>drop.classList.remove('hover');
drop.ondrop=e=>{
  e.preventDefault();drop.classList.remove('hover');
  if (e.dataTransfer.files.length===1) openImage(e.dataTransfer.files[0]);
  else error(word('Drop one JPEG or PNG at a time.','一次請只放一張 JPEG 或 PNG。'));
};
function download(blob,name) {
  const a=document.createElement('a');
  a.href=URL.createObjectURL(blob);
  a.download=name;
  document.body.append(a);
  a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(a.href),60000);
}
byId('plan').onclick=()=>{
  if (!active || busy) return;
  try {
    const text=Perspective.plan(current.name,points,strength(),face);
    download(new Blob([text],{type:'application/json'}),'event-plan.json');
    byId('download-note').textContent=word('Use event-plan.json with your original photo and the Python tool. Keep it private, as it contains the filename and marked areas.',
     '請搭配原圖與 Python 工具使用 event-plan.json。設定包含檔名及標記範圍，請私下保管。');
    byId('download-note').hidden=false;
  } catch(e){error(errors[e.message]||errors.save);}
};
byId('save').onclick=async()=>{
  if(!active||busy)return;
  busy=true;availability();
  const id=revision;
  try{
    const image=current.master,w=image.width,h=image.height;
    const {back}=Perspective.correction(w,h,points,strength(),face);
    const canvas=document.createElement('canvas');
    canvas.width=w;canvas.height=h;
    const ctx=canvas.getContext('2d',{alpha:false});
    const src=image.getContext('2d').getImageData(0,0,w,h),dst=ctx.createImageData(w,h);
    Perspective.render(src,dst,back);
    ctx.putImageData(dst,0,0);
    const blob=await new Promise(resolve=>canvas.toBlob(resolve,'image/jpeg',0.94));
    if(!blob)throw Error('save');
    if(revision!==id)return;
    download(blob,current.sample?'corner-seat-sample.jpg':'event-photo-straightened.jpg');
    byId('download-note').textContent=current.sample ?
      word('Sample export. Keep the photo credit and CC BY-SA 2.0 terms below if sharing.','分享範例成品時請保留下方署名及 CC BY-SA 2.0 授權。') :
      word('JPEG prepared locally. Check the saved image at full size before posting.','JPEG 已在裝置上完成，發布前請放大檢查。');
    byId('download-note').hidden=false;
  }catch(e){error(errors[e.message]||errors.save);}
  finally{busy=false;availability();}
};
source.setAttribute('aria-label',word('Original photo','原始照片'));
output.setAttribute('aria-label',word('Corrected photo','校正後的照片'));
availability();
new ResizeObserver(fit).observe(drop);
openImage(null);
