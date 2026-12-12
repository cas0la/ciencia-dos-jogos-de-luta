import json, os, sys, re
P, OUT = sys.argv[1], sys.argv[2]
d = json.load(open(os.path.join(P,'deck.json'), encoding='utf-8'))
css = open(os.path.join(P,'deck.css'), encoding='utf-8').read()
slides = '\n'.join(open(os.path.join(P,'slides',i+'.html'), encoding='utf-8').read().strip() for i in d['order'])
fonts = 'https://fonts.googleapis.com/css2?family=Oswald:wght@400..700&family=Rubik:wght@400..700&family=Space+Mono:wght@400;700&family=VT323&display=swap'
title = d['title']
search = 'Apresentação em tela cheia sobre jogos de luta, feita para uma noite de slides entre amigos. Navega com as setas do teclado ou com o clique do mouse.'
engine_css = r'''
html, body { margin: 0; height: 100%; background: #000; overflow: hidden; }
#viewport { position: fixed; inset: 0; background: #000; cursor: pointer; }
#stage { position: absolute; left: 50%; top: 50%; width: 1920px; height: 1080px; transform-origin: center center; }
#stage > section { position: absolute; left: 0px; top: 0px; width: 1920px; height: 1080px; overflow: hidden; }
:where(#stage) :is(p, h1, h2, h3, ul, ol) { margin: 0; }
#deck { display: none; }
#stage aside { display: none; }
#stage img:not([src]) { visibility: hidden; }
#stage video { display: block; }
.fragment { opacity: 0; transition: opacity 0.3s; }
.fragment.visible { opacity: 1; }
#hint { position: fixed; right: 20px; bottom: 16px; font: 14px/1.4 'Space Mono', 'Courier New', monospace; color: #6E7A72; letter-spacing: 1px; transition: opacity 0.6s; pointer-events: none; }
#hint.off { opacity: 0; }
#bar { position: fixed; left: 0; right: 0; top: 0; display: flex; justify-content: space-between; align-items: center; gap: 16px; padding: calc(env(safe-area-inset-top, 0px) + 12px) max(20px, env(safe-area-inset-right, 0px)) 12px max(20px, env(safe-area-inset-left, 0px)); background: linear-gradient(180deg, rgba(4,8,6,0.92), rgba(4,8,6,0)); transition: opacity 0.35s; z-index: 20; }
#bar.idle { opacity: 0; pointer-events: none; }
#bar [hidden] { display: none !important; }
#bar .grp { margin-left: auto; }
.ctl { font: 22px/1 'VT323', 'Courier New', monospace; letter-spacing: 3px; color: #6CF59A; background: rgba(4,8,6,0.85); border: 2px solid #2E7A4C; padding: 8px 16px; cursor: pointer; text-transform: uppercase; }
.ctl:hover, .ctl:focus-visible { border-color: #6CF59A; color: #DDF5E4; outline: none; }
.ctl[aria-pressed="false"] { color: #E5313B; border-color: #7A2E33; }
.grp { display: flex; gap: 10px; }
#side { position: fixed; left: 0; top: 0; bottom: 0; width: min(340px, 86vw); background: #040806; border-right: 2px solid #2E7A4C; transform: translateX(-102%); transition: transform 0.28s ease; z-index: 30; display: flex; flex-direction: column; }
#side.open { transform: translateX(0); }
#side header { display: flex; justify-content: space-between; align-items: center; padding: calc(env(safe-area-inset-top, 0px) + 14px) 16px 12px max(16px, env(safe-area-inset-left, 0px)); font: 22px/1 'VT323', 'Courier New', monospace; letter-spacing: 3px; color: #6CF59A; }
#list { list-style: none; margin: 0; padding: 0 12px 24px max(12px, env(safe-area-inset-left, 0px)); overflow-y: auto; display: flex; flex-direction: column; gap: 10px; }
#list { scrollbar-width: thin; scrollbar-color: #2E7A4C transparent; }
#list::-webkit-scrollbar { width: 6px; }
#list::-webkit-scrollbar-track { background: transparent; }
#list::-webkit-scrollbar-thumb { background: #2E7A4C; border-radius: 0; }
#list::-webkit-scrollbar-thumb:hover { background: #6CF59A; }
#list button { display: flex; gap: 12px; align-items: center; width: 100%; padding: 6px; background: transparent; border: 2px solid transparent; cursor: pointer; text-align: left; color: #C9E6D2; font: 15px/1.3 'Rubik', Arial, sans-serif; }
#list button:hover, #list button:focus-visible { border-color: #2E7A4C; outline: none; }
#list button[aria-current="true"] { border-color: #6CF59A; }
#list .num { font: 20px/1 'VT323', 'Courier New', monospace; color: #F2B33D; min-width: 26px; }
.thumb { position: relative; width: 144px; height: 81px; flex: none; overflow: hidden; background: #000; }
.thumb > section { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; transform: scale(0.075); transform-origin: 0 0; overflow: hidden; pointer-events: none; }
.thumb aside { display: none; }
.thumb p, .thumb h1, .thumb h2, .thumb h3 { margin: 0; }
.thumb img:not([src]) { visibility: hidden; }
.thumb *, .thumb > section { animation: none !important; transition: none !important; }
#viewport.idle { cursor: none; }
'''
engine_js = r'''
(() => {
  const deck = [...document.querySelectorAll('#deck > section')];
  const stage = document.getElementById('stage');
  const hint = document.getElementById('hint');
  let idx = 0, step = 0, groups = [], cur = null, typer = null, audio = null, noise = null, fsTried = false, soundT = null, autoT = null, introT = null, introAudio = null, voiceAudio = null, advT = null;
  let sound = true; try { sound = localStorage.getItem('deck-sound') !== 'off'; } catch (e) {}
  const bar = document.getElementById('bar'), side = document.getElementById('side'), list = document.getElementById('list'), vp = document.getElementById('viewport');
  const btnSound = document.getElementById('btnSound'), btnSlides = document.getElementById('btnSlides');
  const NAMES = { cover: 'Capa falsa', blackout: 'Tela preta', glitch: 'Estática', mantis: 'Psycho Mantis', codec: 'Codec', takeover: 'Terminal', fim: 'Continue?' };
  function fit() { const s = Math.min(innerWidth / 1920, innerHeight / 1080); stage.style.transform = `translate(-50%, -50%) scale(${s})`; }
  addEventListener('resize', fit); fit();
  function buildGroups(sec) {
    const fr = [...sec.querySelectorAll('.fragment')];
    const ex = fr.filter(f => f.dataset.fragmentIndex != null).map(f => +f.dataset.fragmentIndex);
    let base = ex.length ? Math.max(...ex) + 1 : 0, n = 0; const map = new Map();
    fr.forEach(f => { const k = f.dataset.fragmentIndex != null ? +f.dataset.fragmentIndex : base + (n++); if (!map.has(k)) map.set(k, []); map.get(k).push(f); });
    return [...map.keys()].sort((a, b) => a - b).map(k => map.get(k));
  }
  function prepType(el) {
    if (el.dataset.ready) return; const b = el.querySelector('b');
    el._label = b ? b.outerHTML + ' ' : ''; const c = el.cloneNode(true); const cb = c.querySelector('b'); if (cb) cb.remove();
    el._text = c.textContent.trim(); el.dataset.ready = '1';
  }
  let clickBuf = null;
  function keyClick() {
    if (!sound) return;
    try {
      const a = ctx();
      if (!clickBuf) { const n = Math.floor(a.sampleRate * 0.02); clickBuf = a.createBuffer(1, n, a.sampleRate); const ch = clickBuf.getChannelData(0); for (let k = 0; k < n; k++) ch[k] = (Math.random() * 2 - 1) * Math.pow(1 - k / n, 6); }
      const src = a.createBufferSource(); src.buffer = clickBuf; src.playbackRate.value = 0.85 + Math.random() * 0.4;
      const hp = a.createBiquadFilter(); hp.type = 'bandpass'; hp.frequency.value = 2200 + Math.random() * 1200; hp.Q.value = 1.2;
      const g = a.createGain(); g.gain.value = (0.05 + Math.random() * 0.02) * parseFloat((cur && cur.dataset.clickGain) || '1');
      src.connect(hp).connect(g).connect(a.destination); src.start();
    } catch (e) {}
  }
  function typeEl(el, instant, done) {
    prepType(el); clearInterval(typer); cur.removeAttribute('data-typing');
    if (instant) { el.innerHTML = el._label + el._text; if (done) done(el); return; }
    el.innerHTML = el._label + '<span class="tt"></span><span class="tcur"></span>';
    const tt = el.querySelector('.tt'); let i = 0; cur.dataset.typing = '1';
    typer = setInterval(() => { i++; tt.textContent = el._text.slice(0, i); if (i % 2 === 0 && el._text[i - 1] !== ' ') keyClick(); if (i >= el._text.length) { clearInterval(typer); cur.removeAttribute('data-typing'); if (done) done(el); } }, 32);
  }
  function showStep(n, instant, done) {
    clearInterval(typer); clearTimeout(autoT); cur.removeAttribute('data-typing');
    groups.forEach((g, i) => g.forEach(f => { f.classList.toggle('visible', i < n); f.classList.toggle('current-fragment', i === n - 1); }));
    const g = groups[n - 1]; if (!g) { cur.removeAttribute('data-talk'); return; }
    g.forEach(f => { if (f.dataset.speaker) cur.dataset.talk = f.dataset.speaker; if (f.classList.contains('type')) typeEl(f, instant, done); });
  }
  function ctx() { if (!audio) audio = new (window.AudioContext || window.webkitAudioContext)(); if (audio.state === 'suspended') audio.resume(); return audio; }
  function startStatic() {
    try {
      const a = ctx(), len = a.sampleRate * 2, buf = a.createBuffer(1, len, a.sampleRate), ch = buf.getChannelData(0);
      for (let i = 0; i < len; i++) ch[i] = (Math.random() * 2 - 1) * (Math.random() < 0.003 ? 1 : 0.55);
      const src = a.createBufferSource(); src.buffer = buf; src.loop = true;
      const bp = a.createBiquadFilter(); bp.type = 'bandpass'; bp.frequency.value = 2600; bp.Q.value = 0.45;
      const g = a.createGain(); g.gain.setValueAtTime(0, a.currentTime); const sg = parseFloat((cur && cur.dataset.staticGain) || '0.2'); g.gain.linearRampToValueAtTime(sound ? sg : 0, a.currentTime + 0.05);
      src.connect(bp).connect(g).connect(a.destination); src.start(); noise = { src, g }; if (!sound) g.gain.value = 0;
      const dk = cur && cur.dataset.staticDuck; if (dk) { const at = parseFloat(cur.dataset.duckAt || '0'); noise.duckT = setTimeout(() => { if (!noise || noise.src !== src) return; noise.ducked = true; if (sound) g.gain.setTargetAtTime(parseFloat(dk), a.currentTime, 0.12); }, at * 1000); }
    } catch (e) {}
  }
  const alertAudio = new Audio('assets/alert.mp3'); alertAudio.preload = 'auto'; let alertOk = true;
  alertAudio.addEventListener('error', () => { alertOk = false; });
  function playAlert() {
    if (!sound) return;
    if (alertOk) { try { alertAudio.currentTime = 0; alertAudio.volume = 0.9; const p = alertAudio.play(); if (p) p.catch(() => {}); return; } catch (e) {} }
    try {
      const a = ctx(), t = a.currentTime + 0.03, out = a.createGain(); out.gain.value = 0.32;
      const d = a.createDelay(); d.delayTime.value = 0.13; const fb = a.createGain(); fb.gain.value = 0.32;
      out.connect(a.destination); out.connect(d); d.connect(fb).connect(d); d.connect(a.destination);
      [[880, 0], [1318.5, 0.085]].forEach(([fq, dt]) => {
        const o = a.createOscillator(), g = a.createGain(); o.type = 'square'; o.frequency.setValueAtTime(fq, t + dt);
        g.gain.setValueAtTime(0, t + dt); g.gain.linearRampToValueAtTime(1, t + dt + 0.006); g.gain.exponentialRampToValueAtTime(0.001, t + dt + 0.65);
        o.connect(g).connect(out); o.start(t + dt); o.stop(t + dt + 0.7);
      });
    } catch (e) {}
  }
  function stopMedia() {
    clearTimeout(advT);
    try { alertAudio.pause(); } catch (e) {}
    if (voiceAudio) { try { voiceAudio.pause(); } catch (e) {} voiceAudio = null; }
    clearTimeout(introT); if (introAudio) { try { introAudio.pause(); } catch (e) {} introAudio = null; }
    clearInterval(typer); clearTimeout(soundT); clearTimeout(autoT);
    if (noise && audio) { const { src, g } = noise, t = audio.currentTime; g.gain.cancelScheduledValues(t); g.gain.setValueAtTime(g.gain.value, t); g.gain.linearRampToValueAtTime(0, t + 0.12); src.stop(t + 0.15); noise = null; }
    stage.querySelectorAll('video').forEach(v => v.pause());
  }
  function startNoise(cv) {
    const c = cv.getContext('2d'), w = cv.width, h = cv.height, img = c.createImageData(w, h), d = img.data; let last = 0;
    function frame(t) {
      if (!stage.contains(cv)) return;
      if (t - last > 45) { last = t; const gr = cv.dataset.tint === 'green'; for (let k = 0; k < d.length; k += 4) { const v = (Math.random() * 235 + 10) | 0; if (gr) { d[k] = v * 0.22; d[k + 1] = v * 0.95; d[k + 2] = v * 0.55; } else { d[k] = d[k + 1] = d[k + 2] = v; } d[k + 3] = 255; } c.putImageData(img, 0, 0); }
      requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  }
  function fitFrames(sec) {
    sec.querySelectorAll('.bossimg').forEach(img => {
      const body = sec.querySelector('.kbody'); if (!body) return;
      const kids = [...body.children]; if (!kids.length) return;
      let top = Infinity, bot = -Infinity;
      kids.forEach(k => { top = Math.min(top, k.offsetTop); bot = Math.max(bot, k.offsetTop + k.offsetHeight); });
      if (isFinite(top) && bot > top) { img.style.top = top + 'px'; img.style.height = (bot - top) + 'px'; }
    });
  }
  function render(i, steps = 0) {
    stopMedia(); idx = i; stage.innerHTML = ''; cur = deck[i].cloneNode(true); stage.appendChild(cur);
    cur.querySelectorAll('img[data-video]').forEach(img => {
      const v = document.createElement('video'); v.className = img.className; if (img.getAttribute('style')) v.setAttribute('style', img.getAttribute('style'));
      v.src = img.dataset.video; if (img.getAttribute('src')) v.poster = img.getAttribute('src');
      v.playsInline = true; v.preload = 'auto'; v.dataset.sound = img.dataset.videoSound === 'on' ? '1' : ''; v.muted = !(sound && v.dataset.sound); v.loop = img.dataset.videoLoop !== 'off';
      v.setAttribute('aria-label', img.alt || ''); img.replaceWith(v);
      if (cur.dataset.autoadvance === 'video') v.addEventListener('ended', () => { if (stage.contains(v)) next(); });
      const p = v.play(); if (p) p.catch(() => { v.muted = true; v.play().catch(() => {}); });
    });
    cur.querySelectorAll('canvas.noise').forEach(startNoise);
    if (cur.dataset.intro && !steps) {
      cur.classList.add('incoming');
      if (sound) { try { introAudio = new Audio(cur.dataset.intro); introAudio.volume = 0.9; const pa = introAudio.play(); if (pa) pa.catch(() => {}); } catch (e) {} }
      introT = setTimeout(endIntro, parseInt(cur.dataset.introMs || '3000', 10));
    } else if (cur.dataset.auto === 'seq' && !steps) autoT = setTimeout(autoNext, 1200);
    fitFrames(cur); if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { if (cur) fitFrames(cur); });
    groups = buildGroups(cur); step = Math.min(steps, groups.length); if (step) showStep(step, true);
    if (cur.dataset.voice && !steps) { try { voiceAudio = new Audio(cur.dataset.voice); voiceAudio.muted = !sound; const pv = voiceAudio.play(); if (pv) pv.catch(() => {}); } catch (e) {} }
    if (cur.dataset.advanceMs && !steps) { const me = cur; advT = setTimeout(() => { if (cur === me) next(); }, parseInt(cur.dataset.advanceMs, 10)); }
    if (cur.dataset.sound === 'alert') soundT = setTimeout(playAlert, 120);
    if (cur.dataset.sound === 'static') { const dl = parseFloat(cur.dataset.soundDelay || '0'); if (dl > 0) soundT = setTimeout(startStatic, dl * 1000); else startStatic(); }
    try { history.replaceState(null, '', '#' + (i + 1)); } catch (e) {}
    list.querySelectorAll('button').forEach((b, k) => b.setAttribute('aria-current', k === i ? 'true' : 'false'));
    const locked = i < 2; btnSlides.hidden = locked; if (locked) closeSide();
  }
  function setSound(on) {
    sound = on; try { localStorage.setItem('deck-sound', on ? 'on' : 'off'); } catch (e) {}
    btnSound.setAttribute('aria-pressed', on ? 'true' : 'false'); btnSound.textContent = on ? 'Som: on' : 'Som: off';
    stage.querySelectorAll('video').forEach(v => { v.muted = !(on && v.dataset.sound); });
    if (noise && audio) noise.g.gain.setTargetAtTime(on ? parseFloat((cur && (noise.ducked ? cur.dataset.staticDuck : cur.dataset.staticGain)) || '0.2') : 0, audio.currentTime, 0.03);
    if (voiceAudio) voiceAudio.muted = !on;
  }
  function label(sec) {
    if (NAMES[sec.id]) return NAMES[sec.id];
    const h = sec.querySelector('h1, h2, .stmt, .mt'); return h ? h.textContent.replace(/\s+/g, ' ').trim() : sec.id;
  }
  function buildList() {
    if (list.childElementCount) return;
    deck.forEach((sec, k) => {
      const li = document.createElement('li'), b = document.createElement('button'); b.type = 'button';
      const th = document.createElement('span'); th.className = 'thumb'; const c = sec.cloneNode(true); c.removeAttribute('id'); th.appendChild(c);
      const n = document.createElement('span'); n.className = 'num'; n.textContent = String(k + 1).padStart(2, '0');
      const t = document.createElement('span'); t.textContent = label(sec);
      b.append(th, n, t); b.addEventListener('click', e => { e.stopPropagation(); closeSide(); render(k, 0); });
      li.appendChild(b); list.appendChild(li);
    });
    list.querySelectorAll('button').forEach((b, k) => b.setAttribute('aria-current', k === idx ? 'true' : 'false'));
  }
  function openSide() { buildList(); side.classList.add('open'); btnSlides.setAttribute('aria-expanded', 'true'); btnSlides.textContent = 'Ocultar slides · Tab'; const c = list.querySelector('[aria-current="true"]'); if (c) c.scrollIntoView({ block: 'center' }); }
  function closeSide() { side.classList.remove('open'); btnSlides.setAttribute('aria-expanded', 'false'); btnSlides.textContent = 'Mostrar slides · Tab'; }
  function autoFs() { if (fsTried) return; fsTried = true; try { if (!document.fullscreenElement && document.documentElement.requestFullscreen) document.documentElement.requestFullscreen().catch(() => {}); } catch (e) {} }
  let idleT = null;
  function wake() { bar.classList.remove('idle'); vp.classList.remove('idle'); clearTimeout(idleT); idleT = setTimeout(() => { if (!side.classList.contains('open') && !bar.matches(':hover')) { bar.classList.add('idle'); vp.classList.add('idle'); } }, 2500); }
  addEventListener('mousemove', wake); wake();
  btnSlides.addEventListener('click', e => { e.stopPropagation(); side.classList.contains('open') ? closeSide() : openSide(); });
  document.getElementById('btnClose').addEventListener('click', e => { e.stopPropagation(); closeSide(); });
  btnSound.addEventListener('click', e => { e.stopPropagation(); setSound(!sound); });
  document.getElementById('btnRestart').addEventListener('click', e => { e.stopPropagation(); closeSide(); render(0); });
  document.getElementById('btnFs').addEventListener('click', e => { e.stopPropagation(); fsTried = true; toggleFs(); });
  bar.addEventListener('click', e => e.stopPropagation()); side.addEventListener('click', e => e.stopPropagation());
  setSound(sound);
  function endIntro() {
    clearTimeout(introT); if (!cur || !cur.classList.contains('incoming')) return;
    if (introAudio) { try { introAudio.pause(); } catch (e) {} introAudio = null; }
    cur.classList.remove('incoming'); cur.classList.add('tuning'); startStatic();
    introT = setTimeout(() => {
      if (!cur) return; cur.classList.remove('tuning');
      if (noise && audio) { const { src, g } = noise, t = audio.currentTime; g.gain.cancelScheduledValues(t); g.gain.setValueAtTime(g.gain.value, t); g.gain.linearRampToValueAtTime(0, t + 0.08); src.stop(t + 0.1); noise = null; }
      if (cur.dataset.auto === 'seq') autoT = setTimeout(autoNext, 600);
    }, 700);
  }
  function autoNext() {
    if (!cur || cur.dataset.auto !== 'seq' || step >= groups.length) return;
    step++; showStep(step, false, el => { autoT = setTimeout(autoNext, 1400 + (el._text || '').length * 22); });
  }
  function next() { hint.classList.add('off'); if (cur && cur.classList.contains('incoming')) { endIntro(); return; } if (step < groups.length) { if (cur.dataset.auto === 'seq') { clearTimeout(autoT); autoNext(); return; } step++; showStep(step, false); } else if (idx < deck.length - 1) render(idx + 1, 0); }
  function prev() { hint.classList.add('off'); if (step > 0) { step--; showStep(step, true); } else if (idx > 0) render(idx - 1, Infinity); }
  function toggleFs() { try { if (document.fullscreenElement) document.exitFullscreen(); else document.documentElement.requestFullscreen(); } catch (e) {} }
  addEventListener('keydown', e => {
    if (e.key === 'Tab') { e.preventDefault(); if (idx < 2) return; side.classList.contains('open') ? closeSide() : openSide(); return; }
    if (e.key === 'Escape' && side.classList.contains('open')) { closeSide(); return; }
    if (e.target.closest && e.target.closest('#bar, #side') && (e.key === ' ' || e.key === 'Enter')) return;
    if (['ArrowRight', 'PageDown', ' ', 'ArrowDown'].includes(e.key)) { e.preventDefault(); next(); }
    else if (['ArrowLeft', 'PageUp', 'Backspace', 'ArrowUp'].includes(e.key)) { e.preventDefault(); prev(); }
    else if (e.key === 'f' || e.key === 'F') { e.preventDefault(); fsTried = true; toggleFs(); }
    else if (e.key === 'r' || e.key === 'R') { closeSide(); render(0); }
    else if (e.key === 'Home') render(0); else if (e.key === 'End') render(deck.length - 1);
  });
  vp.addEventListener('click', () => next());
  addEventListener('contextmenu', e => { e.preventDefault(); prev(); });
  setTimeout(() => hint.classList.add('off'), 6000);
  const h = parseInt(location.hash.slice(1), 10); render(h > 1 && h <= deck.length ? h - 1 : 0);
})();
'''
body = f'''<div id="viewport"><div id="stage"></div></div>
<div id="deck">
{slides}
</div>
<div id="bar" role="toolbar" aria-label="Controles da apresentação">
<button class="ctl" id="btnSlides" type="button" aria-expanded="false" aria-controls="side">Mostrar slides · Tab</button>
<div class="grp"><button class="ctl" id="btnRestart" type="button">Reiniciar · R</button><button class="ctl" id="btnFs" type="button">Tela cheia · F</button><button class="ctl" id="btnSound" type="button" aria-pressed="true">Som: on</button></div>
</div>
<nav id="side" aria-label="Slides"><header><span>SLIDES</span><button class="ctl" id="btnClose" type="button">Fechar</button></header><ol id="list"></ol></nav>
<p id="hint">→ ou clique avança · ← volta · R reinicia · Tab slides · F tela cheia</p>
<script>{engine_js}</script>'''
head = f'''<title>{title}</title>
<meta name="claude:search" content="{search}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{fonts}">
<style>{engine_css}
{css}</style>'''
os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT,'artifact.html'),'w',encoding='utf-8').write(head+'\n'+body+'\n')
full = f'''<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{head.replace('<meta name="claude:search" content="'+search+'">', '<meta name="description" content="'+search+'">')}
</head>
<body>
{body}
</body>
</html>
'''
open(os.path.join(OUT,'index.html'),'w',encoding='utf-8').write(full)
print(len(d['order']), 'slides;', os.path.getsize(os.path.join(OUT,'index.html')), 'bytes')
