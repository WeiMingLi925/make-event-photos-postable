'use strict';

// Both pages work as static files. The language switch never includes a local file path.
const inChinese = new URLSearchParams(location.search).get('lang') === 'zh-TW';
const word = (english, chinese) => inChinese ? chinese : english;
const byId = id => document.getElementById(id);
const language = byId('language');
function keepSection() {
  language.href = (inChinese ? '?lang=en' : '?lang=zh-TW') + location.hash;
}
if (inChinese) {
  document.documentElement.lang = 'zh-Hant';
  document.title = document.querySelector('main').dataset.title + ' · Make Event Photos Postable';
  document.querySelectorAll('[data-zh]').forEach(el => { el.textContent = el.dataset.zh; });
  document.querySelectorAll('img[data-alt]').forEach(el => { el.alt = el.dataset.alt; });
  document.querySelectorAll('a[data-local]').forEach(el => { el.href = el.getAttribute('href') + '?lang=zh-TW'; });
  document.querySelectorAll('a[data-zh-link]').forEach(el => { el.href = el.dataset.zhLink; });
  language.lang = 'en';
  language.hreflang = 'en';
  language.textContent = 'English';
}
keepSection();
window.addEventListener('hashchange', keepSection);
