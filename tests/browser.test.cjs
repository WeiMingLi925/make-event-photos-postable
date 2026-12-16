'use strict';
// No network, npm install, or access to personal photos is needed.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const checkPhoto = require('../docs/demo/image-header.js');
const {correction, project, plan, render} = require('../docs/demo/projection.js');

const root = join(__dirname, '..');
const corners = [[57.6,44],[89,36.6],[89.6,48.6],[57.9,52.8]];
const face = [[32,64],[40,78]];
const read = name => readFileSync(join(root, name));
const header = (buffer, file, size=buffer.length) =>
  checkPhoto(buffer.buffer.slice(buffer.byteOffset, buffer.byteOffset+buffer.length), file, size);

test('the stage demo reproduces the angle and keeps the crop on the source', () => {
  const result = correction(960,640,corners,.5);
  assert.equal(result.before.toFixed(1),'8.9');
  assert.equal(result.after.toFixed(1),'4.5');
  assert.equal(result.gap, null);
  assert.equal(result.amount,.5);
  for (const x of [0,480,959]) for (const y of [0,320,639]) {
    const [u,v] = project(result.back,[x,y]);
    assert.ok(u>=0 && u<=959 && v>=0 && v<=639);
  }
});

test('the face box limits the correction and reports the largest sampled ratio gap', () => {
  const result = correction(960,640,corners,.5,face);
  assert.equal(result.amount,.2);
  assert.equal((100*result.gap).toFixed(2),'3.64');
  assert.ok(result.after < result.before);
  for (const amount of [.1,.25,.5,.75,1]) {
    const p = correction(960,640,corners,amount,face);
    assert.ok(p.gap>=0 && p.gap<=.04 && p.amount<=amount);
  }
});

test('crossed corners, tiny screens and malformed regions fail before resampling', () => {
  const run = (q,s=.5,b=null) => correction(960,640,q,s,b);
  assert.throws(()=>run([...corners].reverse()),/order/);
  assert.throws(()=>run([[50,50],[51,50],[51,51],[50,51]]),/small/);
  assert.throws(()=>run([[10,20],[60,20],[60,40],[-1,50]]),/geometry/);
  assert.throws(()=>run([null,...corners.slice(1)]),/geometry/);
  assert.throws(()=>run(corners,.5,[[90,55],[50,35]]),/box/);
  assert.throws(()=>run(corners,.5,[]),/box/);
  for(const n of [0,1.01,'0.5',NaN]) assert.throws(()=>run(corners,n),/geometry/);
});

test('the pixel sampler preserves an identity transform, including the last row and column', () => {
  const input = {width:2,height:2,data:Uint8ClampedArray.of(
    0,0,0,255, 255,0,0,255, 0,255,0,255, 0,0,255,255)};
  const output = {data:new Uint8ClampedArray(16)};
  render(input,output,[[1,0,0],[0,1,0],[0,0,1]]);
  assert.deepEqual(output.data, input.data);
  render(input,output,[[1,0,.5],[0,1,.5],[0,0,1]]);
  assert.deepEqual([...output.data.slice(0,4)],[64,64,64,255]);
});

test('a Python plan holds one plain filename, percentages and settings, without image data', () => {
  const file = '會場 02.JPG';
  assert.deepEqual(JSON.parse(plan(file,corners,.5,face)),{
    [file]: {perspective:corners.flat(), perspective_strength:.5, keep_color:true,
             no_faces:true, preserve_face:[[32,64,40,78]]}
  });
  for (const bad of ['../x.jpg','folder/x.jpg','a\\b.jpg','.hidden.jpg','C:photo.png','x\nx.png','a.svg',null])
    assert.throws(()=>plan(bad,corners,.5,null),/name/);
});

test('real example JPEG and PNG headers pass, mixed formats and oversized inputs fail', () => {
  const jpg = read('examples/corner-seat.jpg');
  const png = read('examples/workshop-agenda.png');
  assert.equal(header(jpg,'room.jpeg'),960*640);
  assert.equal(header(png,'page.PNG'),png.readUInt32BE(16)*png.readUInt32BE(20));
  assert.throws(()=>header(jpg,'room.png'),/format/);
  assert.throws(()=>header(png,'slide.jpg'),/format/);
  assert.throws(()=>header(jpg,'room.jpg',24*1024*1024+1),/size/);
  assert.throws(()=>header(jpg.subarray(0,12),'room.jpg'),/format/);
  assert.throws(()=>header(Buffer.from('<svg></svg>'),'s.png'),/format/);
  const animated = Buffer.from(png);
  animated.write('acTL',37);
  assert.throws(()=>header(animated,'x.png'),/format/);
  for (const [w,h] of [[8000,6000],[32,64],[1024,128]]) {
    const bad = Buffer.from(png);
    bad.writeUInt32BE(w,16);
    bad.writeUInt32BE(h,20);
    assert.throws(()=>header(bad,'x.png'),/pixels/);
  }
});

test('the demo has local scripts and no form submission or data connection', () => {
  for (const file of ['index.html','straighten.html']) {
    const page = read('docs/'+file).toString();
    assert.match(page,/connect-src 'none'/);
    assert.match(page,/form-action 'none'/);
    assert.match(page,/script-src 'self'/);
    assert.doesNotMatch(page,/<form\b/i);
    for(const [tag] of page.matchAll(/<script\b[^>]*>/gi))
      assert.match(tag,/^<script defer src="demo\/[a-z-]+\.js">$/);
  }
});
