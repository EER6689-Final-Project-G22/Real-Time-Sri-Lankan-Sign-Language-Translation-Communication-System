/* SignBridge SLSL – browser client.
   Everything shown here comes from the API; there are no hard-coded results. */
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const pct = x => (100 * x).toFixed(1) + '%';

async function api(path, opts = {}) {
  const r = await fetch('/api' + path, opts);
  let body = null;
  try { body = await r.json(); } catch { /* not JSON */ }
  if (!r.ok) throw new Error(body?.detail ? (typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail)) : `HTTP ${r.status}`);
  return body;
}
const postJSON = (path, data) => api(path, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data)});
function setStatus(el, text, kind = '') { el.className = 'status-box ' + kind; el.textContent = text; }

/* ------------------------------------------------------------ navigation */
function show(view) {
  $$('.view').forEach(v => v.classList.toggle('active', v.id === 'view-' + view));
  $$('.tabs button').forEach(b => b.setAttribute('aria-selected', b.dataset.view === view));
  if (view === 'model') loadModelPage();
  history.replaceState(null, '', '#' + view);
}
$$('.tabs button').forEach(b => b.onclick = () => show(b.dataset.view));
$$('[data-go]').forEach(b => b.onclick = () => show(b.dataset.go));

/* ------------------------------------------------------------ system health */
let health = null;
async function pollHealth() {
  try {
    health = await api('/health');
    const rec = health.recognition, rag = health.rag, pill = $('#sys');
    const loading = rec.loading || rag.loading;
    const problems = [rec.error && 'recognition', rag.error && 'RAG'].filter(Boolean);
    pill.className = 'pill ' + (problems.length ? 'bad' : loading ? '' : 'ok');
    pill.textContent = problems.length ? `Not available: ${problems.join(', ')}` : loading ? 'Loading AI models…' : 'System ready';
    $('#homeRec').textContent = rec.ready ? 'Recognition model loaded.' : rec.loading ? 'Loading recognition model…' : 'Unavailable: ' + rec.error;
    $('#homeRag').textContent = rag.ready ? `RAG ready (${rag.embedding_model.split('/').pop()}${rag.llm_rerank ? ' + Claude re-rank' : ', local only'}). ${health.vocabulary.with_video}/${health.vocabulary.concepts} phrases have a sign video.`
      : rag.loading ? 'Loading Sinhala embedding model…' : 'Unavailable: ' + rag.error;
    if (loading) setTimeout(pollHealth, 1500);
  } catch { $('#sys').className = 'pill bad'; $('#sys').textContent = 'Server not reachable'; setTimeout(pollHealth, 3000); }
}

/* ------------------------------------------------------------ conversation log */
const conversation = [];
function addLog(text, from, detail) {
  conversation.push({text, from, detail, at: new Date()});
  renderLog();
}
function renderLog() {
  $$('[data-log]').forEach(el => {
    el.innerHTML = conversation.length ? '' : '<p class="empty">No messages yet. Results from both directions appear here.</p>';
    for (const m of conversation) {
      const d = document.createElement('div');
      d.className = 'msg ' + (m.from === 'sign' ? 'from-sign' : 'from-text');
      d.innerHTML = `<small>${m.from === 'sign' ? 'Visitor (SLSL → සිංහල)' : 'Officer (සිංහල → SLSL)'} · ${m.at.toLocaleTimeString()}${m.detail ? ' · ' + esc(m.detail) : ''}</small>${esc(m.text)}`;
      el.append(d);
    }
    el.scrollTop = el.scrollHeight;
  });
}
$$('[data-clear-log]').forEach(b => b.onclick = () => { conversation.length = 0; renderLog(); });

/* ------------------------------------------------------------ SLSL -> Sinhala */
const cam = $('#cam'), canvas = document.createElement('canvas');
const FPS = 10, END_GAP = 6, MAX_FRAMES = 45;  // a sign ends after 0.6 s without hands
let stream = null, running = false, session = 0, timer = null;
let queue = [], frames = [], gap = 0, lastText = null;

const mode = () => $('#mode').value;
const sleep = ms => new Promise(r => setTimeout(r, ms));

function snapshot() {
  const w = 640, h = Math.round(cam.videoHeight * 640 / cam.videoWidth);
  canvas.width = w; canvas.height = h;
  const g = canvas.getContext('2d');
  g.save();
  if ($('#mirror').checked) { g.translate(w, 0); g.scale(-1, 1); }
  g.drawImage(cam, 0, 0, w, h); g.restore();
  return new Promise(r => canvas.toBlob(r, 'image/jpeg', 0.8));
}
/* Detects a blank / blocked camera picture (lens shutter closed, camera-off
   key, Windows "camera blocked" placeholder): almost all pixels are near black. */
function cameraLooksBlocked() {
  if (!cam.videoWidth) return false;
  const c = document.createElement('canvas'); c.width = 64; c.height = 48;
  const g = c.getContext('2d'); g.drawImage(cam, 0, 0, 64, 48);
  const px = g.getImageData(0, 0, 64, 48).data;
  let dark = 0;
  for (let i = 0; i < px.length; i += 4) if (px[i] + px[i + 1] + px[i + 2] < 60) dark++;
  return dark / (64 * 48) > 0.85;
}
const BLOCKED_MSG = 'The camera is sending a blank/blocked picture. Open the laptop’s camera privacy shutter (slider above the screen) or press the camera on/off key (Fn + camera icon), then press Stop and Start again.';

async function landmarksOf(blob) {
  const fd = new FormData(); fd.append('file', blob, 'frame.jpg');
  return api('/recognition/landmarks', {method: 'POST', body: fd});
}

/* Continuous mode: frames stream to the server; a sign ends when the hands
   disappear for 0.6 s (or after 4.5 s). */
function grab() {
  if (!running || mode() !== 'auto' || !cam.videoWidth || queue.length > 20) return;  // drop frames if the server is behind
  queue.push(snapshot());
}

/* Timed mode: 3-2-1 countdown, then exactly 32 frames at 10 fps (3.2 s) - the
   same length and frame rate as the SSL400 training clips. */
async function recordTimed() {
  if (!running) return;
  if (cameraLooksBlocked()) { setStatus($('#recStatus'), BLOCKED_MSG, 'bad'); return; }
  $('#recordSign').disabled = true;
  const cd = $('#countdown'); cd.hidden = false;
  for (const n of [3, 2, 1]) { cd.textContent = n; await sleep(700); if (!running) { cd.hidden = true; return; } }
  cd.textContent = 'SIGN NOW';
  const blobs = [];
  for (let i = 0; i < 32 && running; i++) {
    blobs.push(snapshot());
    $('#frameMeter').style.width = (100 * (i + 1) / 32) + '%';
    await sleep(100);
  }
  cd.hidden = true;
  setStatus($('#recStatus'), 'Extracting landmarks…', 'busy');
  const feats = [];
  try {
    for (const b of await Promise.all(blobs)) { const r = await landmarksOf(b); if (r.hand) feats.push(r.features); }
    frames = feats; await finishSign();
  } catch (e) { setStatus($('#recStatus'), 'Server error: ' + e.message, 'bad'); }
  $('#frameMeter').style.width = '0';
  if (running) $('#recordSign').disabled = false;
}
$('#recordSign').onclick = recordTimed;

async function worker(id) {
  while (running && id === session) {
    if (!queue.length) { await new Promise(r => setTimeout(r, 30)); continue; }
    const blob = await queue.shift();
    if (!blob) continue;
    try {
      const r = await landmarksOf(blob);
      if (id !== session) return;
      if (r.hand) { frames.push(r.features); gap = 0; setStatus($('#recStatus'), `Watching the sign… ${frames.length} frames`, 'busy'); }
      else if (frames.length) gap++;
      else if (cameraLooksBlocked()) setStatus($('#recStatus'), BLOCKED_MSG, 'bad');
      else setStatus($('#recStatus'), 'Ready. Show your hands to the camera and sign.', '');
      $('#frameMeter').style.width = Math.min(100, 100 * frames.length / MAX_FRAMES) + '%';
      if (frames.length && (gap >= END_GAP || frames.length >= MAX_FRAMES)) await finishSign();
    } catch (e) { setStatus($('#recStatus'), 'Server error: ' + e.message, 'bad'); await new Promise(r => setTimeout(r, 1000)); }
  }
}

async function finishSign() {
  const seq = frames; frames = []; gap = 0; $('#frameMeter').style.width = '0';
  setStatus($('#recStatus'), 'Recognising…', 'busy');
  try { renderRecognition(await postJSON('/recognition/predict', {frames: seq})); }
  catch (e) { setStatus($('#recStatus'), 'Recognition failed: ' + e.message, 'bad'); }
}

function renderRecognition(r) {
  const box = $('#recResult');
  $('#top5').innerHTML = r.top5.length ? '' : '<li class="empty">—</li>';
  r.top5.forEach(p => {
    const li = document.createElement('li');
    li.innerHTML = `<button title="Use this sign">${esc(p.si)} <small>(${esc(p.en)})</small></button><span>${pct(p.confidence)}</span><div class="bar"><span style="width:${100 * p.confidence}%"></span></div>`;
    li.querySelector('button').onclick = () => acceptSign(p, 'picked by user');
    $('#top5').append(li);
  });
  if (r.status === 'recognised') {
    box.className = 'result';
    box.innerHTML = `<div class="si">${esc(r.best.si)}</div><div class="en">${esc(r.best.en)}</div><div class="conf">Confidence ${pct(r.best.confidence)} (threshold ${pct(r.threshold)})</div>`;
    acceptSign(r.best, 'confidence ' + pct(r.best.confidence), false);
    setStatus($('#recStatus'), 'Sign recognised. Sign again for the next word.', 'ok');
  } else {
    box.className = 'result ' + (r.status === 'uncertain' ? 'uncertain' : 'none');
    box.innerHTML = `<div class="si">?</div><div class="en">${esc(r.message)}</div>` +
      (r.top5.length ? `<div class="conf">Best guess ${pct(r.top5[0].confidence)} is below the ${pct(r.threshold)} threshold.</div>` : '');
    setStatus($('#recStatus'), r.message, 'warn');
  }
}

function acceptSign(p, detail, render = true) {
  lastText = p.si; $('#speak').disabled = false;
  if (render) {
    $('#recResult').className = 'result';
    $('#recResult').innerHTML = `<div class="si">${esc(p.si)}</div><div class="en">${esc(p.en)}</div><div class="conf">${esc(detail)}</div>`;
  }
  addLog(p.si, 'sign', detail);
}

$('#startRec').onclick = async () => {
  if (!health?.recognition?.ready) { setStatus($('#recStatus'), health?.recognition?.error || 'The recognition model is still loading. Please wait.', 'warn'); return; }
  if (!navigator.mediaDevices?.getUserMedia) { setStatus($('#recStatus'), 'This browser cannot open a camera. Use Chrome/Edge on http://localhost.', 'bad'); return; }
  try { stream = await navigator.mediaDevices.getUserMedia({video: {width: 640, height: 480}}); }
  catch (e) {
    const msg = {
      NotAllowedError: 'Camera permission was denied. Allow the camera (icon in the address bar) and press Start again.',
      NotFoundError: 'No camera was found on this device. Connect a webcam and press Start again.',
      NotReadableError: 'The camera is being used by another application (Zoom, Teams…). Close it and press Start again.',
      NotSupportedError: 'This browser/page cannot open a camera. Use Chrome or Edge at http://localhost:8000/app.',
    }[e.name] || 'Could not open the camera: ' + e.message;
    setStatus($('#recStatus'), msg, 'bad'); return;
  }
  cam.srcObject = stream; $('#camEmpty').hidden = true; $('#camBadge').hidden = false;
  running = true; queue = []; frames = []; gap = 0;
  $('#startRec').disabled = true; $('#stopRec').disabled = false; $('#mode').disabled = true;
  setTimeout(() => { if (running && cameraLooksBlocked()) setStatus($('#recStatus'), BLOCKED_MSG, 'bad'); }, 1500);
  if (mode() === 'timed') {
    $('#recordSign').disabled = false;
    setStatus($('#recStatus'), 'Camera on. Press “Record sign”, wait for the countdown, then sign once.');
  } else {
    setStatus($('#recStatus'), 'Ready. Show your hands to the camera and sign. Lower your hands when finished.');
    timer = setInterval(grab, 1000 / FPS); worker(++session);
  }
};
$('#stopRec').onclick = async () => {
  running = false; session++; clearInterval(timer);
  stream?.getTracks().forEach(t => t.stop()); stream = null; cam.srcObject = null;
  $('#camEmpty').hidden = false; $('#camBadge').hidden = true; $('#countdown').hidden = true;
  $('#startRec').disabled = false; $('#stopRec').disabled = true; $('#recordSign').disabled = true; $('#mode').disabled = false;
  if (mode() === 'auto' && frames.length) await finishSign(); else setStatus($('#recStatus'), 'Recognition stopped.');
};
$('#mirror').onchange = () => cam.classList.toggle('mirror', $('#mirror').checked);
$('#clearSign').onclick = () => {
  lastText = null; $('#speak').disabled = true;
  $('#recResult').className = 'result empty-state'; $('#recResult').innerHTML = '<p class="empty">No sign recognised yet.</p>';
  $('#top5').innerHTML = '<li class="empty">—</li>';
};

/* Text-to-speech: uses a Sinhala voice if the operating system has one. */
function sinhalaVoice() { return speechSynthesis.getVoices().find(v => v.lang?.toLowerCase().startsWith('si')); }
$('#speak').onclick = () => {
  if (!lastText || !('speechSynthesis' in window)) { $('#ttsNote').textContent = 'Speech is not supported in this browser.'; return; }
  const u = new SpeechSynthesisUtterance(lastText); u.lang = 'si-LK';
  const v = sinhalaVoice(); if (v) u.voice = v;
  $('#ttsNote').textContent = v ? `Speaking with “${v.name}”.` : 'No Sinhala (si-LK) voice is installed on this computer, so the browser may not pronounce it correctly. Add a Sinhala voice in Windows Settings → Time & language → Speech, or use Chrome on Android.';
  speechSynthesis.cancel(); speechSynthesis.speak(u);
};

/* ------------------------------------------------------------ Sinhala -> SLSL */
const vid = $('#signVid');
function playVideo(url, label) {
  vid.hidden = !url; $('#vidEmpty').hidden = !!url;
  if (url) { vid.src = url; vid.play().catch(() => {}); }
  else $('#vidEmpty').textContent = `No sign video is available for “${label}”. Run python -m scripts.prepare_dataset to copy it from the dataset.`;
}
function selectPhrase(c, how) {
  $('#matched').className = 'result';
  $('#matched').innerHTML = `<div class="si">${esc(c.phrase || c.si)}</div><div class="en">Concept: ${esc(c.concept_id || c.id)}${c.score != null ? ' · similarity ' + c.score.toFixed(3) : ''}</div><div class="conf">${esc(how)}</div>`;
  playVideo(c.video, c.phrase || c.si);
  addLog(c.phrase || c.si, 'text', how);
}

async function translate() {
  const text = $('#msg').value.trim();
  if (!text) { setStatus($('#ragStatus'), 'Please type a Sinhala message first.', 'warn'); return; }
  setStatus($('#ragStatus'), 'Preprocessing → embedding → retrieving → validating…', 'busy');
  $('#translate').disabled = true;
  try {
    const r = await postJSON('/rag/query', {text});
    const kind = {match: 'ok', uncertain: 'warn', no_match: 'bad'}[r.status];
    setStatus($('#ragStatus'), `${r.status.replace('_', ' ').toUpperCase()}: ${r.message}`, kind);
    $('#ragPipe').textContent = `Normalised input: “${r.normalised}”. Thresholds: match ≥ ${r.thresholds.match}, uncertain ≥ ${r.thresholds.uncertain}.` + (r.llm_used ? ` Claude re-rank chose: ${r.llm_choice}.` : ' Local retrieval only.');
    $('#top3').innerHTML = r.candidates.length ? '' : '<p class="empty">No candidates.</p>';
    r.candidates.forEach(c => {
      const b = document.createElement('button');
      const isBest = r.best && c.concept_id === r.best.concept_id;
      b.className = 'cand' + (isBest ? ' best' : '') + (c.accepted ? '' : ' rejected');
      b.innerHTML = `<span><b>${esc(c.phrase)}</b> <small>(${esc(c.concept_id)})</small></span><span class="score">${c.score.toFixed(3)}</span>` +
        (c.reasons.length ? `<span class="why">⚠ ${esc(c.reasons.join('; '))}</span>` : '');
      b.disabled = !c.accepted;
      b.title = c.accepted ? 'Confirm this phrase' : 'Rejected: ' + c.reasons.join('; ');
      b.onclick = () => selectPhrase(c, 'confirmed by officer');
      $('#top3').append(b);
    });
    if (r.status === 'match') selectPhrase(r.best, 'automatic match');
    else {
      $('#matched').className = 'result ' + (r.status === 'uncertain' ? 'uncertain' : 'none');
      $('#matched').innerHTML = `<div class="en">${esc(r.status === 'uncertain' ? 'Please confirm one of the retrieved phrases (left) before the video is shown.' : r.message)}</div>`;
      vid.pause(); vid.hidden = true; $('#vidEmpty').hidden = false; $('#vidEmpty').textContent = 'No video shown.';
    }
  } catch (e) { setStatus($('#ragStatus'), 'Translation failed: ' + e.message, 'bad'); }
  $('#translate').disabled = false;
}
$('#translate').onclick = translate;
$('#msg').onkeydown = e => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); translate(); } };
$('#clearText').onclick = () => {
  $('#msg').value = ''; $('#top3').innerHTML = '<p class="empty">—</p>'; $('#ragPipe').textContent = '';
  setStatus($('#ragStatus'), 'Type a Sinhala message and press Translate.');
  $('#matched').className = 'result empty-state'; $('#matched').innerHTML = '<p class="empty">No phrase selected.</p>';
  vid.pause(); vid.hidden = true; $('#vidEmpty').hidden = false; $('#vidEmpty').textContent = 'The approved sign video will play here.';
};

async function loadText() {
  try {
    const ex = await api('/rag/examples');
    $('#examples').innerHTML = '';
    ex.forEach(t => { const c = document.createElement('button'); c.className = 'chip'; c.textContent = t; c.onclick = () => { $('#msg').value = t; translate(); }; $('#examples').append(c); });
    const vocab = await api('/vocabulary');
    $('#vocabCount').textContent = vocab.length; $('#vocab').innerHTML = '';
    vocab.forEach(v => {
      const c = document.createElement('button'); c.className = 'chip' + (v.video ? '' : ' novid');
      c.textContent = v.si; c.title = v.en + (v.video ? '' : ' (no video yet)');
      c.onclick = () => selectPhrase({...v, phrase: v.si, concept_id: v.id}, 'chosen from vocabulary');
      $('#vocab').append(c);
    });
  } catch (e) { $('#examples').textContent = 'Could not load examples: ' + e.message; }
}

/* ------------------------------------------------------------ model & evaluation page */
async function loadModelPage() {
  const el = $('#modelBody');
  const [model, ev, ds] = await Promise.all([api('/model').catch(e => ({error: e.message})), api('/evaluation').catch(() => ({})), api('/dataset').catch(() => ({}))]);
  const rec = ev.recognition, ragAll = ev.rag ? Object.values(ev.rag)[0] : null;
  let h = '';
  if (model.error) h += `<article class="card"><h3>Recognition model</h3><p class="empty">${esc(model.error)}</p></article>`;
  else {
    const t = model.test_metrics || {};
    h += `<div class="grid3">
      <article class="card"><div class="stat">${model.classes.length}</div><div class="stat-label">sign classes (${esc(model.model_name)}, ${esc(model.feature_set)} features)</div></article>
      <article class="card"><div class="stat">${t.accuracy != null ? pct(t.accuracy) : '—'}</div><div class="stat-label">test accuracy (top-1) · top-5 ${t.top5_accuracy != null ? pct(t.top5_accuracy) : '—'}</div></article>
      <article class="card"><div class="stat">${t.macro_f1 != null ? pct(t.macro_f1) : '—'}</div><div class="stat-label">macro F1 · threshold ${pct(model.threshold)}</div></article></div>`;
    h += `<article class="card"><h3>Training data</h3><p>${model.n_train} training videos, ${model.n_test} test videos (split by video; ${esc(model.split_note || '')}).<br>Trained ${esc(model.trained_at)} from ${esc(model.data_source)}.</p></article>`;
  }
  if (rec) {
    h += `<article class="card"><h3>Model comparison (same test split)</h3><table><tr><th>Model</th><th>Features</th><th class="num">Accuracy</th><th class="num">Top-5</th><th class="num">Macro F1</th><th class="num">Train time</th></tr>` +
      rec.comparison.map(c => `<tr><td>${esc(c.model)}${c.selected ? ' ✅' : ''}</td><td>${esc(c.feature_set)}</td><td class="num">${pct(c.accuracy)}</td><td class="num">${pct(c.top5_accuracy)}</td><td class="num">${pct(c.macro_f1)}</td><td class="num">${c.train_seconds}s</td></tr>`).join('') + '</table></article>';
    if (rec.rejection) h += `<article class="card"><h3>Uncertain / unknown handling</h3><p>With threshold ${pct(rec.rejection.threshold)}: ${pct(rec.rejection.test_accepted)} of test signs are answered, precision of answered signs ${pct(rec.rejection.test_precision_when_accepted)}. Signs the model was never trained on (${rec.rejection.unknown_videos} videos of ${rec.rejection.unknown_classes} other classes) are refused ${rec.rejection.unknown_rejected != null ? pct(rec.rejection.unknown_rejected) : '—'} of the time.</p></article>`;
    h += `<article class="card"><h3>Per-class performance (test split)</h3><table><tr><th>Sign</th><th class="num">Precision</th><th class="num">Recall</th><th class="num">F1</th><th class="num">Test videos</th></tr>` +
      Object.entries(rec.per_class).map(([k, v]) => `<tr><td>${esc(k)}</td><td class="num">${pct(v.precision)}</td><td class="num">${pct(v.recall)}</td><td class="num">${pct(v['f1-score'])}</td><td class="num">${v.support}</td></tr>`).join('') + '</table></article>';
    const cm = rec.confusion_matrix;
    h += `<article class="card cm"><h3>Confusion matrix (rows = true, columns = predicted)</h3><table><tr><th></th>${cm.labels.map((l, i) => `<th title="${esc(l)}">${i + 1}</th>`).join('')}</tr>` +
      cm.matrix.map((row, i) => `<tr><th>${i + 1}. ${esc(cm.labels[i])}</th>${row.map((v, j) => `<td style="background:${v ? (i === j ? 'rgba(31,138,76,' : 'rgba(179,38,30,') + Math.min(1, .15 + v / Math.max(...row)) * .6 + ')' : 'transparent'}">${v || ''}</td>`).join('')}</tr>`).join('') + '</table></article>';
  }
  if (ragAll) {
    const s = ragAll.test;
    h += `<article class="card"><h3>RAG evaluation (Sinhala → SLSL, held-out test sentences)</h3><p>Embedding model ${esc(ragAll.model)}; thresholds match ≥ ${ragAll.thresholds.match}, uncertain ≥ ${ragAll.thresholds.uncertain}.</p>
      <table><tr><th>Metric</th><th class="num">Value</th></tr>
      <tr><td>Retrieval top-1 accuracy</td><td class="num">${s['retrieval_top1_%']}%</td></tr>
      <tr><td>Retrieval top-3 accuracy</td><td class="num">${s['retrieval_top3_%']}%</td></tr>
      <tr><td>Correct automatic matches</td><td class="num">${s['autoplay_correct_%']}%</td></tr>
      <tr><td>No-match accuracy (negation / out of domain refused)</td><td class="num">${s['no_match_accuracy_%']}%</td></tr>
      <tr><td>Safe outcomes</td><td class="num">${s['safe_outcome_%']}%</td></tr>
      <tr><td>Wrong automatic video</td><td class="num">${s.wrong_autoplay}</td></tr>
      <tr><td>Mean top-1 similarity (positive / no-match)</td><td class="num">${s.mean_top1_similarity_positive} / ${s.mean_top1_similarity_no_match}</td></tr></table></article>`;
  }
  if (ds.selection) h += `<article class="card"><h3>Selected sign classes (${ds.selection.signs.length})</h3><div class="chips">${ds.selection.signs.map(s => `<span class="chip">${esc(s)}</span>`).join('')}</div><p class="hint">${esc(ds.selection.rule || '')}</p></article>`;
  el.innerHTML = h || '<p class="empty">No evaluation reports yet. Run python -m scripts.train_selected and python -m slsl.rag.evaluate.</p>';
}

/* ------------------------------------------------------------ start */
pollHealth().then(loadText);
const start = location.hash.slice(1);
if (['home', 'sign', 'text', 'model'].includes(start)) show(start);
renderLog();
