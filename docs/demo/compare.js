'use strict';

const viewer = byId('viewer');
const split = byId('split');
let stage = false;
let conflict = false;
const captions = {
  stage: word('Drag to compare. Both views show the same photo. The right side is the saved Python correction.',
              '拖動白線比較。同一張照片，右側是 Python 透視校正的實跑結果。'),
  slide: byId('caption').textContent,
  skipped: word('The times disagree. The Python run kept the ordinary edits and skipped the slide replacement.',
                '兩個時間不一致。這次實跑保留一般校色，跳過投影片合成。')
};
function press(id, yes) {
  byId(id).setAttribute('aria-pressed', String(yes));
}
function position(x) {
  split.value = x;
  viewer.style.setProperty('--x', x + '%');
  const action = stage ? word('Corrected','校正後') : conflict ? word('Skipped','未合成') : word('Restored','補字後');
  const before = word('Before','原圖');
  split.setAttribute('aria-valuetext', before + ' ' + x + '%, ' + action + ' ' + (100-x) + '%');
  byId('left-tag').hidden = x < 23;
  byId('right-tag').hidden = x > 77;
  viewer.querySelector('.rail').hidden = (x === 0 || x === 100);
  press('show-after', x === 0);
  press('show-before', x === 100);
  press('compare', x > 0 && x < 100);
}
function zoom(detail) {
  viewer.classList.toggle('detail',detail);
  split.setAttribute('aria-orientation',detail&&!stage?'vertical':'horizontal');
  byId('zoom').textContent = detail ? word('Full frame ⤢','看全景 ⤢') :
    stage ? word('Zoom in on stage','放大舞台') : word('Zoom in on slide','放大投影');
}
function setResult() {
  const skipped = conflict && !stage;
  const result = byId('after');
  result.src = 'demo/' + (stage ? 'levelled' : skipped ? 'skipped' : 'restored') + '.jpg';
  result.alt = stage ? word('Partially straightened stage','已校正角度的舞台') :
    skipped ? word('The mismatched slide remains blurry','頁面不同，保留模糊的投影') :
    word('Slide lettering restored from the same page','用同頁的近照補回文字');
  byId('right-tag').textContent = stage ? word('Corrected','校正後') :
    skipped ? word('Skipped','未合成') : word('Restored','補字後');
  byId('caption').textContent = stage ? captions.stage : skipped ? captions.skipped : captions.slide;
  position(stage ? 55 : 52);
}
function choose(which) {
  stage = which;
  for (const id of ['intro-slide','evidence']) byId(id).hidden = stage;
  for (const id of ['intro-stage','angle-proof']) byId(id).hidden = !stage;
  press('slide',!stage);
  press('stage',stage);
  viewer.classList.toggle('hall',stage);
  byId('before').src = stage ? 'demo/corner-seat.jpg' : 'demo/wide.jpg';
  byId('before').alt = stage ? word('Oblique view from a corner seat','從角落拍到的傾斜舞台') :
    word('Wide shot with simulated projection blur','模擬投影模糊的原始遠景');
  zoom(!stage);
  setResult();
}
function switchExample(showStage) {
  choose(showStage);
  // Share the selected comparison, including when changing language.
  const target = new URL(location.href);
  target.hash = showStage ? 'stage' : '';
  if (location.protocol !== 'file:') history.replaceState(null,'',target.href);
  keepSection();
}
byId('slide').onclick = () => switchExample(false);
byId('stage').onclick = () => switchExample(true);
byId('zoom').onclick = () => zoom(!viewer.classList.contains('detail'));
byId('show-before').onclick = () => position(100);
byId('show-after').onclick = () => position(0);
byId('compare').onclick = () => position(stage ? 55 : 52);
split.setAttribute('aria-label',word('Compare before and after','調整原圖與成果的顯示比例'));
split.oninput = () => position(Number(split.value));

const matched = byId('status').textContent;
byId('mismatch').onclick = () => {
  conflict = !conflict;
  byId('time').textContent = conflict ? '10:30' : '10:00';
  byId('mismatch').textContent = conflict ? word('Restore 10:00','改回 10:00') : word('Try 10:30 instead','改成 10:30 試試');
  byId('status').textContent = conflict ? word(
    'Skipped. The close-up says 10:00. The edited agenda says 10:30, so the program leaves the slide alone.',
    '近照寫 10:00，修改後的議程寫 10:30。核對失敗，程式保留原投影。') : matched;
  byId('back').hidden = !conflict;
  byId('mismatch').closest('.test').classList.toggle('conflict',conflict);
  press('mismatch',conflict);
  setResult();
};
choose(location.hash === '#stage');
