'use strict';

// Bound image dimensions before letting the browser decode a local file.
// A truncated or atypical header is a reason to request a new export.
function checkPhoto(bytes, filename, fileSize) {
  if (fileSize>24*1024*1024) throw Error('size');
  const d=new DataView(bytes);
  let w,h;
  if (d.byteLength>32 && /\.png$/i.test(filename) &&
      d.getUint32(0)===0x89504e47 && d.getUint32(4)===0x0d0a1a0a &&
      d.getUint32(8)===13 && d.getUint32(12)===0x49484452) {
    w=d.getUint32(16);
    h=d.getUint32(20);
    let i=33;
    for(;i+8<=d.byteLength;) {
      const tag=d.getUint32(i+4);
      if (tag===0x6163544c) throw Error('format'); // animated PNG
      if (tag===0x49444154) break;
      i+=d.getUint32(i)+12;
    }
    if (i+8>d.byteLength) throw Error('format');
  } else if (d.byteLength>12 && /\.jpe?g$/i.test(filename) && d.getUint16(0)===0xffd8) {
    let i=2;
    while(i+9<d.byteLength) {
      if (d.getUint8(i++)!==0xff) break;
      while(i<d.byteLength && d.getUint8(i)===0xff) i++;
      if (i+8>=d.byteLength) break;
      const kind=d.getUint8(i++),length=d.getUint16(i);
      if(length<2||kind===0xda||kind===0xd9) break;
      if(kind===0xc0||kind===0xc1||kind===0xc2) {
        h=d.getUint16(i+3);
        w=d.getUint16(i+5);
        break;
      }
      i+=length;
    }
  }
  if(!w||!h) throw Error('format');
  if(w*h>32000000 || Math.min(w,h)<64 || Math.max(w/h,h/w)>6) throw Error('pixels');
  return w*h;
}
if(typeof module !== 'undefined') module.exports=checkPhoto;
