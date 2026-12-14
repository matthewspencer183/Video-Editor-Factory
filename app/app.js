/* Xưởng Video Matthew - giao diện. Mọi nút gọi API thật của server.py */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const tip = t => `<span class="i" data-tip="${esc(t)}">i</span>`;
async function api(p, body) {
  const r = await fetch(p, body === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  let j; try { j = await r.json(); } catch (e) { j = {}; }
  if (!r.ok) throw new Error(j.error || ('HTTP ' + r.status));
  return j;
}
const kvGet = async (k, d) => { const v = (await api('/api/kv?key=' + k)).v; return v === null || v === undefined ? d : v; };
const kvSet = (k, v) => api('/api/kv', { key: k, value: v });
function toast(m, bad) {
  const t = document.createElement('div');
  t.textContent = m;
  t.style.cssText = 'position:fixed;bottom:24px;right:24px;z-index:999;padding:12px 18px;border-radius:12px;font-size:13.5px;max-width:420px;background:' + (bad ? '#7a1d10' : 'var(--accent)') + ';color:' + (bad ? '#fff' : 'var(--btn-ink)');
  document.body.appendChild(t); setTimeout(() => t.remove(), bad ? 6000 : 2600);
}
const guard = fn => async (...a) => { try { return await fn(...a); } catch (e) { toast(e.message, true); } };
const copy = t => { navigator.clipboard.writeText(t).then(() => toast('Đã sao chép')); };
const ext = p => (p.split('.').pop() || '').toLowerCase();
const isVid = p => ['mp4', 'mov', 'mkv', 'webm'].includes(ext(p));
const isAud = p => ['mp3', 'wav', 'm4a', 'aac'].includes(ext(p));
const isImg = p => ['png', 'jpg', 'jpeg', 'gif'].includes(ext(p));
function media(p) {
  const u = '/files/' + p.split('/').map(encodeURIComponent).join('/');
  if (isVid(p)) return `<div><video controls src="${u}"></video><div class="hint"><a href="${u}" download>Tải về</a> · ${esc(p)}</div></div>`;
  if (isAud(p)) return `<div><audio controls src="${u}"></audio><div class="hint">${esc(p)}</div></div>`;
  if (isImg(p)) return `<div><img src="${u}"><div class="hint">${esc(p)}</div></div>`;
  return `<div class="hint"><a href="${u}" target="_blank">${esc(p)}</a></div>`;
}
/* chạy job nền và hiển thị tiến trình + kết quả vào box */
async function runJob(endpoint, body, box) {
  box.innerHTML = '<div class="job"><span class="st">Đang gửi...</span></div>';
  let j = await api(endpoint, body);
  for (;;) {
    box.innerHTML = `<div class="job"><span class="st ${j.status}">${j.status === 'running' ? '⏳ Đang chạy' : j.status === 'done' ? '✔ Xong' : '✘ Lỗi'}</span> ${esc(j.step || '')} · ${j.secs}s<pre>${esc(j.log.slice(-6).join('\n'))}</pre><div class="out">${j.outputs.map(media).join('')}</div></div>`;
    if (j.status !== 'running') return j;
    await new Promise(r => setTimeout(r, 1500));
    j = await api('/api/job?id=' + j.id);
  }
}
const jobBtn = (btn, endpoint, getBody, box, after) => btn.addEventListener('click', guard(async () => {
  btn.disabled = true;
  try { const b = await getBody(); if (b === null) return; const j = await runJob(endpoint, b, box); if (j.status === 'error') toast('Lỗi: ' + (j.log.slice(-1)[0] || ''), true); else if (after) await after(j); }
  finally { btn.disabled = false; }
}));
let FILES = [];
async function loadFiles() { FILES = await api('/api/files'); return FILES; }
function fileSel(id, re, label) {
  const o = FILES.filter(f => re.test(f.path)).map(f => `<option value="${esc(f.path)}">${esc(f.path)}</option>`).join('');
  return `<div class="fld"><label>${label}</label><div class="row"><select id="${id}" class="fsel"><option value="">${o ? '— chọn file —' : '— chưa có file —'}</option>${o}</select><label class="btn ghost sm" style="cursor:pointer">Tải lên<input type="file" data-up="${id}" hidden></label></div></div>`;
}
function wireUpload(root) {
  $$('input[data-up]', root).forEach(inp => inp.addEventListener('change', guard(async () => {
    const f = inp.files[0]; if (!f) return;
    toast('Đang tải lên ' + f.name + '...');
    const r = await fetch('/api/upload?name=' + encodeURIComponent(f.name), { method: 'POST', body: f });
    const j = await r.json(); if (!r.ok) throw new Error(j.error);
    await loadFiles(); const sel = $('#' + inp.dataset.up); sel.insertAdjacentHTML('beforeend', `<option value="${esc(j.path)}">${esc(j.path)}</option>`); sel.value = j.path; toast('Đã tải lên');
  })));
}
function parseSrt(t) {
  return t.replace(/\r/g, '').split(/\n\n+/).map(b => {
    const l = b.trim().split('\n'); if (l.length < 3) return null;
    const m = l[1].match(/(\d+):(\d+):(\d+)[,.](\d+) --> (\d+):(\d+):(\d+)[,.](\d+)/); if (!m) return null;
    return { a: +m[1] * 3600 + +m[2] * 60 + +m[3] + +m[4] / 1000, b: +m[5] * 3600 + +m[6] * 60 + +m[7] + +m[8] / 1000, text: l.slice(2).join(' ') };
  }).filter(Boolean);
}
async function getText(p) { const r = await fetch('/files/' + p.split('/').map(encodeURIComponent).join('/')); return r.text(); }
async function persona() { const b = await kvGet('brains', []); const act = await kvGet('brain_active', ''); const x = b.find(i => i.name === act); const acc = await kvGet('account', {}); return (x ? 'Kiến thức thương hiệu (' + x.name + '):\n' + x.text + '\n\n' : '') + (acc.brand ? 'Thương hiệu: ' + acc.brand + '. ' : ''); }
const llmAsk = async (prompt, system = '') => (await api('/api/llm', { prompt, system: (await persona()) + system })).text;
const PROJECT = { get: () => kvGet('project', { topic: '', scenes: [], script: '', voice: '' }), set: v => kvSet('project', v) };
const FX = [['pop', 'Bật to (pop)'], ['up', 'Trượt lên'], ['blur', 'Hiện mờ → nét'], ['type', 'Gõ chữ']];
const go = id => { location.hash = id; };

/* ============ CÁC TRANG ============ */
const PAGES = {};
const H = (t, s) => `<div class="top"><h1>${t}<small>${s || ''}</small></h1></div>`;

PAGES.tongquan = async el => {
  await loadFiles(); const d = await api('/api/doctor'); const jobs = await api('/api/jobs');
  const outs = FILES.filter(f => f.path.startsWith('out/') && isVid(f.path));
  const miss = Object.entries(d.tools).filter(([k, v]) => v.need && !v.ok).map(([k]) => k);
  el.innerHTML = H('Tổng quan', 'Thành phẩm và tình trạng xưởng') + `
  <div class="grid g4"><div class="card stat"><b>${outs.length}</b><span>video thành phẩm</span></div>
  <div class="card stat"><b>${jobs.length}</b><span>việc đã chạy</span></div>
  <div class="card stat"><b>${jobs.filter(j => j.status === 'done').length}</b><span>việc thành công</span></div>
  <div class="card stat"><b>${miss.length ? miss.length : '✔'}</b><span>${miss.length ? 'công cụ còn thiếu: ' + miss.join(', ') : 'đủ công cụ'}</span></div></div>
  <div class="row" style="margin:18px 0"><button class="btn" onclick="go('phanloai')">+ Video mới</button>${miss.length ? '<button class="btn ghost" onclick="go(\'caidatcc\')">Cài công cụ còn thiếu</button>' : ''}</div>
  <h2>Thành phẩm gần đây</h2>${outs.length ? `<div class="out">${outs.slice(0, 8).map(f => media(f.path)).join('')}</div>` : '<div class="empty">Chưa có video nào. Bấm "+ Video mới" để bắt đầu.</div>'}`;
};

PAGES.nghiencuu = async el => {
  await loadFiles();
  el.innerHTML = H('Nghiên cứu video triệu view', 'Dán link → tải về → tách frame → phiên âm → phân tích nhịp') + `
  <div class="card"><div class="linkrow"><input class="search" id="url" placeholder="Dán link video (YouTube, TikTok, Facebook...)"><button class="btn" id="dl">Tải về</button></div>
  <div class="hint">Dùng yt-dlp. Một số nền tảng (TikTok, Douyin, Facebook riêng tư) cần đăng nhập/cookies nên có thể bị từ chối.</div><div id="dlbox"></div></div>
  <div class="card" style="margin-top:14px">${fileSel('rv', /\.(mp4|mov|mkv|webm)$/i, 'Video cần phân tích (vừa tải hoặc tải lên)')}
  <div class="row" style="margin-top:8px"><button class="btn" id="an">Phân tích</button>${tip('Lấy thông tin kỹ thuật, 8 frame đại diện, phiên âm bằng Whisper, rồi tính nhịp nói và câu hook 3 giây đầu.')}</div><div id="anbox"></div><div id="res"></div></div>`;
  wireUpload(el);
  jobBtn($('#dl'), '/api/download', () => { const u = $('#url').value.trim(); if (!u) { toast('Dán link trước', true); return null; } return { url: u }; }, $('#dlbox'), async j => { await loadFiles(); const s = $('#rv'); s.insertAdjacentHTML('beforeend', `<option value="${esc(j.outputs[0])}">${esc(j.outputs[0])}</option>`); s.value = j.outputs[0]; });
  $('#an').addEventListener('click', guard(async () => {
    const f = $('#rv').value; if (!f) return toast('Chọn video', true);
    $('#res').innerHTML = '<div class="hint">Đang lấy thông tin và frame...</div>';
    const info = await api('/api/info?file=' + encodeURIComponent(f)); const fr = await api('/api/frames?file=' + encodeURIComponent(f) + '&n=8');
    $('#res').innerHTML = `<div class="pill" style="margin:12px 0"><span>${info.width}x${info.height}</span><span>${info.fps} fps</span><span>${info.duration.toFixed(1)}s</span><span>${info.vcodec}/${info.acodec || 'không âm'}</span></div><div class="frames">${fr.map(x => `<div class="fr" style="padding:0;position:relative"><img src="/files/${x.path}" style="width:100%;height:100%;object-fit:cover;border-radius:10px"><span style="position:absolute;left:6px;bottom:4px;background:#000a;color:#fff;padding:0 5px;border-radius:5px">${x.t}s</span></div>`).join('')}</div><div id="trbox"></div><div id="sum"></div>`;
    const j = await runJob('/api/transcribe', { file: f, lang: 'auto' }, $('#trbox'));
    if (j.status !== 'done') return toast('Phiên âm lỗi', true);
    const srtPath = j.outputs.find(o => o.endsWith('.srt')); const segs = parseSrt(await getText(srtPath));
    const words = segs.reduce((a, s) => a + s.text.split(/\s+/).length, 0); const span = segs.length ? segs[segs.length - 1].b - segs[0].a : 1;
    const hook = segs.filter(s => s.a < 3).map(s => s.text).join(' ');
    const out = { source: f, duration: info.duration, wpm: Math.round(words / span * 60), segments: segs.length, hook, srt: srtPath, beats: segs.map(s => ({ t: s.a.toFixed(1) + 's', text: s.text })) };
    $('#sum').innerHTML = `<h2>Kết quả phân tích</h2><div class="grid g3"><div class="card stat"><b>${out.wpm}</b><span>từ/phút (nhịp nói)</span></div><div class="card stat"><b>${segs.length}</b><span>đoạn thoại</span></div><div class="card stat"><b>${(info.duration / Math.max(1, segs.length)).toFixed(1)}s</b><span>trung bình mỗi đoạn</span></div></div>
    <div class="note" style="margin-top:12px"><b>Hook 3 giây đầu:</b> ${esc(hook || '(không có lời trong 3 giây đầu)')}</div>
    <div class="row"><button class="btn" id="sv">Lưu thành template</button><button class="btn ghost" id="ai">Phân tích cấu trúc bằng AI</button><button class="btn ghost" id="mk">Tạo kịch bản theo cấu trúc</button></div><div id="aibox" class="ptx" style="max-height:none"></div>`;
    $('#sv').onclick = guard(async () => { const t = await kvGet('my_templates', []); t.push({ id: 'r' + Date.now(), name: 'Từ video: ' + f, kind: 'nghiên cứu', origin: 'Phân tích video bạn đã nghiên cứu', beats: segs.slice(0, 12).map(s => ({ t: s.a.toFixed(0) + 's', name: s.text.slice(0, 40), note: s.text })) }); await kvSet('my_templates', t); toast('Đã lưu vào Kho → Template'); });
    $('#ai').onclick = guard(async () => { $('#aibox').textContent = 'Đang hỏi AI...'; $('#aibox').textContent = await llmAsk('Phân tích cấu trúc kịch bản video này (hook, vấn đề, giá trị, CTA, nhịp). Phụ đề:\n' + segs.map(s => s.a.toFixed(0) + 's: ' + s.text).join('\n'), 'Bạn là chuyên gia phân tích video ngắn. Trả lời tiếng Việt, gọn, theo gạch đầu dòng.'); });
    $('#mk').onclick = guard(async () => { const p = await PROJECT.get(); p.script = segs.map(s => s.text).join('\n'); p.topic = 'Dựa trên cấu trúc video ' + f; p.scenes = segs.slice(0, 10).map((s, i) => ({ text: s.text.slice(0, 60), sub: '', secs: Math.max(1.5, +(s.b - s.a).toFixed(1)), bg: i % 2 ? '#0d0a16' : '#3f1979', bg2: i % 2 ? '#7c3aed' : '#6be594', fx: FX[i % 4][0] })); await PROJECT.set(p); toast('Đã chuyển sang Kịch bản'); go('kichban'); });
  }));
};

PAGES.kichban = async el => {
  const P = await PROJECT.get(); const tpl = [...(await api('/api/templates')), ...(await kvGet('my_templates', []))];
  const row = (s, i) => `<div class="sr" data-i="${i}"><b>${i + 1}</b><input data-k="text" value="${esc(s.text)}" placeholder="Chữ chính"><input data-k="sub" value="${esc(s.sub || '')}" placeholder="Chữ phụ"><input data-k="secs" type="number" step="0.5" min="1" value="${s.secs}"><select data-k="fx">${FX.map(f => `<option value="${f[0]}" ${s.fx === f[0] ? 'selected' : ''}>${f[1]}</option>`).join('')}</select><input data-k="bg" type="color" value="${s.bg || '#3f1979'}"><input data-k="bg2" type="color" value="${s.bg2 || '#6be594'}"><button class="btn ghost sm" data-del="${i}">✕</button></div>`;
  el.innerHTML = H('Kịch bản & Storyboard', 'Viết kịch bản, chia cảnh, chọn màu và hiệu ứng chữ cho từng cảnh') + `
  <div class="card"><div class="fld"><label>Chủ đề / ý tưởng</label><input type="text" id="topic" value="${esc(P.topic)}" placeholder="VD: 3 mẹo chăm sóc da mùa hanh khô"></div>
  <div class="row"><select id="tpl"><option value="">— chọn template cấu trúc —</option>${tpl.map(t => `<option value="${esc(t.id)}">${esc(t.name)}</option>`).join('')}</select><button class="btn ghost" id="fromT">Tạo khung cảnh từ template</button><button class="btn" id="ai">AI viết kịch bản</button>${tip('Khung từ template chạy ngay, không cần AI. "AI viết kịch bản" cần khoá model ở Kết nối.')}</div></div>
  <h2>Lời bình (dùng cho Voice)</h2><textarea id="script" placeholder="Lời bình đọc xuyên suốt video...">${esc(P.script)}</textarea>
  <h2>Danh sách cảnh</h2><div id="scenes">${P.scenes.length ? P.scenes.map(row).join('') : '<div class="empty">Chưa có cảnh. Tạo từ template hoặc thêm cảnh.</div>'}</div>
  <div class="row" style="margin-top:10px"><button class="btn ghost" id="add">+ Cảnh mới</button><button class="btn" id="save">Lưu</button><button class="btn ghost" onclick="go('voice')">Sang Voice →</button><button class="btn ghost" onclick="go('edithh')">Dựng hoạt hình →</button></div>`;
  const collect = () => { P.topic = $('#topic').value; P.script = $('#script').value; P.scenes = $$('#scenes .sr').map(r => { const o = {}; $$('[data-k]', r).forEach(i => o[i.dataset.k] = i.type === 'number' ? +i.value || 2 : i.value); return o; }); return P; };
  const redraw = () => PAGES.kichban(el);
  $('#save').onclick = guard(async () => { await PROJECT.set(collect()); toast('Đã lưu'); });
  $('#add').onclick = () => { collect(); P.scenes.push({ text: 'Cảnh mới', sub: '', secs: 3, fx: 'pop', bg: '#3f1979', bg2: '#6be594' }); PROJECT.set(P).then(redraw); };
  $$('[data-del]', el).forEach(b => b.onclick = () => { collect(); P.scenes.splice(+b.dataset.del, 1); PROJECT.set(P).then(redraw); });
  $('#fromT').onclick = guard(async () => { const t = tpl.find(x => x.id === $('#tpl').value); if (!t) return toast('Chọn template', true); collect(); P.scenes = t.beats.map((b, i) => ({ text: b.name, sub: b.note.slice(0, 70), secs: 3, fx: FX[i % 4][0], bg: i % 2 ? '#0d0a16' : '#3f1979', bg2: i % 2 ? '#7c3aed' : '#6be594' })); await PROJECT.set(P); redraw(); });
  $('#ai').onclick = guard(async () => {
    collect(); if (!P.topic) return toast('Nhập chủ đề', true);
    const t = tpl.find(x => x.id === $('#tpl').value); const sk = await kvGet('prompt_active', null);
    $('#ai').disabled = true; toast('AI đang viết...');
    try {
      const txt = await llmAsk(`Chủ đề: ${P.topic}\n${t ? 'Cấu trúc: ' + t.beats.map(b => b.t + ' ' + b.name + ' (' + b.note + ')').join('; ') : ''}\nTrả về JSON thuần (không giải thích) dạng {"script":"lời bình liền mạch","scenes":[{"text":"chữ chính ngắn","sub":"chữ phụ","secs":3}]}. 5-8 cảnh.`, (sk ? sk.prompt.slice(0, 1500) + '\n' : '') + 'Bạn là biên kịch video ngắn tiếng Việt.');
      const j = JSON.parse(txt.slice(txt.indexOf('{'), txt.lastIndexOf('}') + 1));
      P.script = j.script; P.scenes = j.scenes.map((s, i) => ({ sub: '', fx: FX[i % 4][0], bg: i % 2 ? '#0d0a16' : '#3f1979', bg2: i % 2 ? '#7c3aed' : '#6be594', ...s })); await PROJECT.set(P); redraw();
    } finally { $('#ai').disabled = false; }
  });
};

PAGES.voice = async el => {
  const P = await PROJECT.get(); const v = await api('/api/voices'); const st = await kvGet('settings', {});
  const opts = Object.entries({ edge: 'Edge TTS (miễn phí, có tiếng Việt)', say: 'macOS say (miễn phí, chỉ trên Mac)', openai: 'OpenAI TTS (cần khoá)' }).map(([k, n]) => `<option value="${k}">${n}</option>`).join('');
  el.innerHTML = H('Voice', 'Tạo giọng đọc từ lời bình') + `
  <div class="card"><div class="row"><div class="fld"><label>Công cụ giọng</label><select id="eng">${opts}</select></div><div class="fld"><label>Giọng</label><select id="vc"></select></div><div class="fld"><label>Tốc độ ${tip('+0% là bình thường, +15% nhanh hơn, -10% chậm hơn')}</label><input type="text" id="rate" value="+0%" style="width:90px"></div></div>
  <div class="fld"><label>Lời bình</label><textarea id="txt">${esc(P.script)}</textarea></div>
  <div class="row"><button class="btn ghost" id="test">▶ Nghe thử (câu đầu)</button><button class="btn" id="all">Tạo file giọng cả kịch bản</button>${fileSel('own', /\.(mp3|wav|m4a|aac)$/i, 'Hoặc dùng voice có sẵn').replace('class="fld"', 'class="fld" style="margin:0"')}</div><div id="box"></div></div>`;
  wireUpload(el);
  const fill = () => { const l = v[$('#eng').value] || []; $('#vc').innerHTML = l.map(x => `<option value="${esc(x[0])}">${esc(x[1])}</option>`).join(''); };
  $('#eng').onchange = fill; fill(); if (st.engine) { $('#eng').value = st.engine; fill(); }
  const body = (t) => ({ text: t, engine: $('#eng').value, voice: $('#vc').value, rate: $('#rate').value });
  const save = async j => { const p = await PROJECT.get(); p.voice = j.outputs[0]; p.script = $('#txt').value; await PROJECT.set(p); toast('Đã gắn giọng vào dự án'); };
  jobBtn($('#test'), '/api/tts', () => { const t = $('#txt').value.trim().split(/(?<=[.!?])\s/)[0]; return t ? body(t) : (toast('Nhập lời bình', true), null); }, $('#box'));
  jobBtn($('#all'), '/api/tts', () => { const t = $('#txt').value.trim(); return t ? body(t) : (toast('Nhập lời bình', true), null); }, $('#box'), save);
  $('#own').onchange = guard(async () => { if ($('#own').value) { const p = await PROJECT.get(); p.voice = $('#own').value; await PROJECT.set(p); toast('Dùng voice: ' + p.voice); } });
};

PAGES.phanloai = el => {
  const c = (id, ic, t, d, b) => `<div class="card click big" onclick="go('${id}')"><div class="ic">${ic}</div><h2 style="margin:0 0 6px">${t}</h2><p style="color:var(--text3)">${d}</p><div class="tag" style="margin-top:12px">${b}</div></div>`;
  el.innerHTML = H('Chọn loại video', 'Mỗi loại có quy trình riêng') + `<div class="grid hero3">
  ${c('editraw', '✂', 'Video dựng từ Source thật', 'Clip quay thật: cắt đoạn thừa, khử ồn, tăng sáng, làm mịn, phụ đề, b-roll, nhạc.', 'ffmpeg + whisper · chạy offline')}
  ${c('edithh', '✏', 'Video Hoạt hình Code', 'Cảnh chữ động dựng bằng Remotion từ kịch bản, ghép giọng đọc.', 'Remotion · chạy offline')}
  ${c('editgen', '◈', 'Video Gen AI', 'Sinh clip bằng mô hình AI (fal.ai) rồi ghép vào xưởng.', 'cần khoá fal.ai · trả phí theo lượt')}</div>`;
};

PAGES.editraw = async el => {
  await loadFiles(); const dflt = await kvGet('defaults', { cut_silence: true, audio_clean: true, bright: true, sharp: true, denoise: false, smooth: false, burn_captions: false });
  const tg = (k, n, t) => `<div class="tg ${dflt[k] ? 'on' : ''}" data-o="${k}">${n}${tip(t)}</div>`;
  el.innerHTML = H('Dựng video từ Source thật', 'Sáu bước, bước nào cũng chạy được riêng') + `
  <div class="steps">
  <div class="step"><div class="n">1</div><div class="body"><h3>Xử lý source</h3><p>Bật/tắt từng thứ rồi chạy.</p>${fileSel('f1', /\.(mp4|mov|mkv|webm)$/i, 'Video gốc')}
   <div class="sw">${tg('cut_silence', 'Cắt đoạn lặng/ậm ờ', 'Phát hiện khoảng lặng bằng ffmpeg silencedetect rồi cắt bỏ. Chưa cắt được từ đệm "ờ, ừm" cụ thể.')}${tg('denoise', 'Giảm nhiễu hình', 'hqdn3d - giảm hạt khi quay thiếu sáng')}${tg('bright', 'Tăng sáng/màu', 'Tăng nhẹ sáng, tương phản, bão hoà')}${tg('smooth', 'Làm mịn da', 'Bộ lọc bilateral làm mịn nhẹ toàn khung (không nhận diện khuôn mặt)')}${tg('sharp', 'Làm nét', 'unsharp mask')}${tg('audio_clean', 'Khử ồn + chuẩn âm lượng', 'afftdn + loudnorm -16 LUFS')}${tg('burn_captions', 'Chèn phụ đề', 'Phiên âm bằng Whisper rồi ghi chữ lên hình')}</div><div id="b1"></div></div><button class="btn run" id="r1">Chạy bước 1</button></div>
  <div class="step"><div class="n">2</div><div class="body"><h3>Dựng đường dây thô</h3><p>Video chính + b-roll chèn theo mốc + giọng + nhạc nền (tự hạ nhỏ nhạc).</p>${fileSel('f2', /\.(mp4|mov|mkv|webm)$/i, 'Video chính (thường là kết quả bước 1)')}
   <div id="br"></div><button class="btn ghost sm" id="addbr">+ Thêm b-roll</button>
   ${fileSel('vo', /\.(mp3|wav|m4a|aac)$/i, 'Voice (tuỳ chọn)')}${fileSel('mu', /\.(mp3|wav|m4a|aac)$/i, 'Nhạc nền / SFX (tuỳ chọn)')}<div id="b2"></div></div><button class="btn run" id="r2">Chạy bước 2</button></div>
  <div class="step"><div class="n">3</div><div class="body"><h3>Ghép nhiều đoạn + chuyển cảnh</h3><p>Chọn 2 video trở lên, ghép bằng hiệu ứng chuyển cảnh.</p><div id="jl"></div><button class="btn ghost sm" id="addj">+ Thêm đoạn</button>
   <div class="row"><div class="fld"><label>Kiểu chuyển cảnh</label><select id="xk">${['fade', 'wipeleft', 'slideleft', 'circleopen', 'dissolve', 'zoomin', 'pixelize', 'fadeblack'].map(x => `<option>${x}</option>`).join('')}</select></div><div class="fld"><label>Giây</label><input type="number" id="xd" value="0.5" step="0.1" min="0.2" style="width:80px"></div></div><div id="b3"></div></div><button class="btn run" id="r3">Chạy bước 3</button></div>
  <div class="step"><div class="n">4</div><div class="body"><h3>Phụ đề</h3><p>Phiên âm, sửa chữ, chèn lên video ở trang <a href="#caption" style="color:var(--accent-ink)">Phụ đề tự động</a>.</p></div><button class="btn run ghost" onclick="go('caption')">Mở Phụ đề</button></div>
  <div class="step"><div class="n">5</div><div class="body"><h3>Sound Effect tạo sẵn</h3><p>Âm thanh ngắn tổng hợp bằng ffmpeg (không cần tải), dùng làm nhạc/SFX ở bước 2.</p><div class="sw">${['whoosh', 'pop', 'ding', 'click', 'impact'].map(n => `<div class="tg" data-sfx="${n}">${n}</div>`).join('')}</div><div id="b5"></div></div></div>
  <div class="step"><div class="n">6</div><div class="body"><h3>Xuất</h3><p>Mọi kết quả nằm trong thư mục <code>~/VideoFactory/out</code> và hiện ở Tổng quan.</p></div><button class="btn run ghost" onclick="go('tongquan')">Xem thành phẩm</button></div></div>`;
  wireUpload(el);
  $$('.tg[data-o]', el).forEach(t => t.onclick = () => t.classList.toggle('on'));
  const opts = () => Object.fromEntries($$('.tg[data-o]', el).map(t => [t.dataset.o, t.classList.contains('on')]));
  const after = (sel) => async j => { await loadFiles(); const o = j.outputs[0]; ['f2'].forEach(id => { const s = $('#' + id); s.insertAdjacentHTML('beforeend', `<option value="${esc(o)}">${esc(o)}</option>`); s.value = o; }); };
  jobBtn($('#r1'), '/api/process', () => $('#f1').value ? { file: $('#f1').value, options: opts() } : (toast('Chọn video gốc', true), null), $('#b1'), after());
  const vopt = FILES.filter(f => /\.(mp4|mov|mkv|webm)$/i.test(f.path)).map(f => `<option>${esc(f.path)}</option>`).join('');
  $('#addbr').onclick = () => $('#br').insertAdjacentHTML('beforeend', `<div class="row" style="margin:6px 0"><select class="bf fsel"><option value="">— b-roll —</option>${vopt}</select>Tại giây <input type="number" class="ba" value="2" style="width:70px"> dài <input type="number" class="bl" value="3" style="width:70px"></div>`);
  $('#addj').onclick = () => $('#jl').insertAdjacentHTML('beforeend', `<div class="row" style="margin:6px 0"><select class="jf fsel"><option value="">— đoạn —</option>${vopt}</select></div>`);
  $('#addj').click(); $('#addj').click();
  jobBtn($('#r2'), '/api/assemble', () => { if (!$('#f2').value) return (toast('Chọn video chính', true), null); return { main: $('#f2').value, voice: $('#vo').value, music: $('#mu').value, broll: $$('#br .row').map(r => ({ file: $('.bf', r).value, at: +$('.ba', r).value, len: +$('.bl', r).value })).filter(b => b.file) }; }, $('#b2'));
  jobBtn($('#r3'), '/api/xfade', () => { const f = $$('.jf', el).map(s => s.value).filter(Boolean); return f.length >= 2 ? { files: f, kind: $('#xk').value, dur: +$('#xd').value } : (toast('Chọn ít nhất 2 đoạn', true), null); }, $('#b3'));
  $$('[data-sfx]', el).forEach(t => t.onclick = guard(async () => { await runJob('/api/sfx', { name: t.dataset.sfx }, $('#b5')); await loadFiles(); }));
};

PAGES.edithh = async el => {
  await loadFiles(); const P = await PROJECT.get();
  el.innerHTML = H('Video Hoạt hình Code', 'Cảnh chữ động bằng Remotion, dựng từ danh sách cảnh ở Kịch bản') + `
  <div class="card">${P.scenes.length ? `<div class="pill">${P.scenes.map((s, i) => `<span>${i + 1}. ${esc(s.text)} · ${s.secs}s</span>`).join('')}</div>` : '<div class="empty">Chưa có cảnh. <a href="#kichban" style="color:var(--accent-ink)">Tạo ở Kịch bản</a>.</div>'}
  <div class="row" style="margin-top:12px"><div class="fld"><label>Khung hình</label><select id="fm"><option>9:16</option><option>16:9</option><option>1:1</option></select></div>${fileSel('vv', /\.(mp3|wav|m4a|aac)$/i, 'Giọng đọc (tuỳ chọn)')}</div><button class="btn" id="go">Render hoạt hình</button><div class="hint">Lần render đầu mất ~20-60 giây (Remotion khởi động trình duyệt nền).</div><div id="box"></div></div>`;
  wireUpload(el); if (P.voice) { const s = $('#vv'); if (![...s.options].some(o => o.value === P.voice)) s.insertAdjacentHTML('beforeend', `<option>${esc(P.voice)}</option>`); s.value = P.voice; }
  jobBtn($('#go'), '/api/scenes', () => P.scenes.length ? { scenes: P.scenes, voice: $('#vv').value, format: $('#fm').value } : (toast('Chưa có cảnh', true), null), $('#box'));
};

PAGES.editgen = async el => {
  const d = await api('/api/config'); const has = d.keys.fal;
  const M = [['fal-ai/veo3', 'Veo 3 (text → video)'], ['fal-ai/kling-video/v2/master/text-to-video', 'Kling 2 (text → video)'], ['fal-ai/flux/dev', 'Flux (text → ảnh)']];
  el.innerHTML = H('Video Gen AI', 'Sinh clip/ảnh bằng mô hình AI qua fal.ai') + `<div class="note">${has ? '✔ Đã có khoá fal.ai.' : '⚠ Chưa có khoá fal.ai. Vào <a href="#ketnoi" style="color:var(--accent-ink)">Kết nối</a> để dán khoá.'} Mỗi lần sinh tốn tiền theo bảng giá fal.ai. <b>Phần này chưa được kiểm chứng bằng khoá thật trong bản v0.1.0.</b></div>
  <div class="card"><div class="fld"><label>Mô hình (đường dẫn fal)</label><select id="md">${M.map(m => `<option value="${m[0]}">${m[1]}</option>`).join('')}</select></div><div class="fld"><label>Prompt</label><textarea id="pr" placeholder="Mô tả cảnh cần sinh..."></textarea></div><button class="btn" id="go">Sinh</button><div id="box"></div></div>`;
  jobBtn($('#go'), '/api/fal', () => $('#pr').value.trim() ? { model: $('#md').value, input: { prompt: $('#pr').value } } : (toast('Nhập prompt', true), null), $('#box'));
};

PAGES.caption = async el => {
  await loadFiles();
  el.innerHTML = H('Phụ đề tự động', 'Whisper phiên âm → sửa chữ → dịch → chèn lên video') + `<div class="card">${fileSel('cf', /\.(mp4|mov|mkv|webm|mp3|wav|m4a)$/i, 'Video/audio')}
  <div class="row"><div class="fld"><label>Ngôn ngữ nói</label><select id="lg"><option value="auto">Tự nhận</option><option value="vi">Tiếng Việt</option><option value="en">English</option><option value="zh">中文</option><option value="th">ไทย</option><option value="ja">日本語</option></select></div><button class="btn" id="tr">▶ Tạo phụ đề</button></div><div id="b1"></div></div>
  <div class="card" style="margin-top:14px"><h2 style="margin-top:0">Chỉnh sửa & dịch</h2><textarea id="srt" style="min-height:220px;font-family:Menlo,monospace;font-size:12px" placeholder="Nội dung SRT hiện ở đây sau khi phiên âm..."></textarea>
  <div class="row" style="margin-top:8px"><select id="tl"><option>English</option><option>Tiếng Việt</option><option>中文</option><option>ไทย</option><option>日本語</option></select><button class="btn ghost" id="tx">Dịch bằng AI (giữ mốc thời gian)</button></div></div>
  <div class="card" style="margin-top:14px"><h2 style="margin-top:0">Kiểu chữ & chèn lên hình</h2><div class="row"><div class="fld"><label>Cỡ chữ</label><input type="number" id="sz" value="14" style="width:80px"></div><div class="fld"><label>Màu</label><input type="color" id="co" value="#ffffff"></div><div class="fld"><label>Vị trí</label><select id="ps"><option value="duoi">Dưới</option><option value="giua">Giữa</option><option value="tren">Trên</option></select></div></div><button class="btn" id="bn">Chèn phụ đề vào video</button><div id="b2"></div></div>`;
  wireUpload(el);
  jobBtn($('#tr'), '/api/transcribe', () => $('#cf').value ? { file: $('#cf').value, lang: $('#lg').value } : (toast('Chọn file', true), null), $('#b1'), async j => { const s = j.outputs.find(o => o.endsWith('.srt')); if (s) $('#srt').value = await getText(s); });
  $('#tx').onclick = guard(async () => { if (!$('#srt').value.trim()) return toast('Chưa có phụ đề', true); $('#tx').disabled = true; try { $('#srt').value = await llmAsk('Dịch toàn bộ phần lời trong file SRT sau sang ' + $('#tl').value + '. Giữ nguyên số thứ tự và dòng mốc thời gian. Chỉ trả về nội dung SRT.\n\n' + $('#srt').value, 'Bạn là dịch giả phụ đề.'); } finally { $('#tx').disabled = false; } });
  jobBtn($('#bn'), '/api/burn', () => $('#cf').value && $('#srt').value.trim() ? { file: $('#cf').value, srt: $('#srt').value, style: { size: +$('#sz').value, color: $('#co').value, pos: $('#ps').value } } : (toast('Cần file video và nội dung phụ đề', true), null), $('#b2'));
};

PAGES.template = async el => {
  const all = [...(await api('/api/templates')), ...(await kvGet('my_templates', []))];
  el.innerHTML = H('Template kịch bản', 'Khung cấu trúc theo thời gian. Template từ "Nghiên cứu" sẽ hiện thêm ở đây') + `<div class="note">Template mặc định là công thức cấu trúc do tác giả viết, <b>không phải</b> trích từ video triệu view cụ thể nào. Muốn cấu trúc thật từ video viral, dùng trang Nghiên cứu rồi "Lưu thành template".</div>
  <div class="grid g2">${all.map(t => `<div class="card"><div class="row" style="justify-content:space-between"><h3>${esc(t.name)}</h3><span class="tag">${esc(t.kind)}</span></div><div class="hint">${esc(t.origin)}</div>${t.beats.map(b => `<div class="blk"><div class="tm">${esc(b.t)}</div><div><b>${esc(b.name)}</b><p>${esc(b.note)}</p></div></div>`).join('')}<div class="row" style="margin-top:12px"><button class="btn sm" data-use="${esc(t.id)}">Gửi sang Kịch bản</button><button class="btn ghost sm" data-cp="${esc(t.id)}">Sao chép</button></div></div>`).join('')}</div>`;
  $$('[data-cp]', el).forEach(b => b.onclick = () => { const t = all.find(x => x.id === b.dataset.cp); copy(t.name + '\n' + t.beats.map(x => `${x.t} ${x.name}: ${x.note}`).join('\n')); });
  $$('[data-use]', el).forEach(b => b.onclick = guard(async () => { const t = all.find(x => x.id === b.dataset.use); const P = await PROJECT.get(); P.scenes = t.beats.map((x, i) => ({ text: x.name, sub: x.note.slice(0, 70), secs: 3, fx: FX[i % 4][0], bg: i % 2 ? '#0d0a16' : '#3f1979', bg2: i % 2 ? '#7c3aed' : '#6be594' })); await PROJECT.set(P); go('kichban'); }));
};

PAGES.prompts = async el => {
  el.innerHTML = H('Prompt', 'Thư viện lấy từ cộng đồng, có ghi nguồn') + `<div class="note">Nguồn: <a href="https://github.com/f/prompts.chat" target="_blank" style="color:var(--accent-ink)">github.com/f/prompts.chat</a> (trước đây awesome-chatgpt-prompts, hơn 180k sao). Bấm đồng bộ để tải về máy và lọc các prompt liên quan video/nội dung. Kiểm tra giấy phép của từng prompt trước khi dùng thương mại.</div><div id="body"></div>`;
  const draw = async () => {
    let d = null; try { d = await api('/api/prompts'); } catch (e) { }
    if (!d) { $('#body').innerHTML = '<div class="card"><button class="btn" id="sync">Đồng bộ từ prompts.chat</button><div id="sb"></div></div>'; return jobBtn($('#sync'), '/api/prompts_sync', () => ({}), $('#sb'), draw); }
    $('#body').innerHTML = `<div class="row"><input class="search" id="q" placeholder="Tìm trong ${d.items.length} prompt (lọc từ ${d.total})..." style="margin:0"><button class="btn ghost sm" id="sync">Đồng bộ lại</button></div><div id="sb"></div><div id="lst"></div>`;
    jobBtn($('#sync'), '/api/prompts_sync', () => ({}), $('#sb'), draw);
    const show = () => { const q = $('#q').value.toLowerCase(); const l = d.items.filter(x => (x.act + x.prompt).toLowerCase().includes(q)).slice(0, 40); $('#lst').innerHTML = l.map((x, i) => `<div class="pr"><div class="tx"><b>${esc(x.act)}</b> <span class="hint">· ${esc(x.contributor)}</span><div class="ptx">${esc(x.prompt)}</div></div><div><button class="btn ghost sm" data-c="${i}">Sao chép</button> <button class="btn sm" data-u="${i}">Dùng khi viết kịch bản</button></div></div>`).join('') || '<div class="empty">Không có kết quả</div>'; $$('[data-c]', el).forEach(b => b.onclick = () => copy(l[b.dataset.c].prompt)); $$('[data-u]', el).forEach(b => b.onclick = guard(async () => { await kvSet('prompt_active', l[b.dataset.u]); toast('Sẽ dùng "' + l[b.dataset.u].act + '" khi AI viết kịch bản'); })); };
    $('#q').oninput = show; show();
  };
  draw();
};

PAGES.kho = async el => {
  const act = await kvGet('skill_active', []);
  el.innerHTML = H('Kỹ năng', 'Skill dạng SKILL.md. Có sẵn trong repo, hoặc nhập từ GitHub') + `<div class="card"><div class="row"><input class="search" id="rp" placeholder="chủ/repo, ví dụ anthropics/skills" style="margin:0"><button class="btn" id="imp">+ Nhập skill từ GitHub</button></div><div class="hint">Chạy git clone --depth 1 rồi quét mọi SKILL.md. Nguồn đáng tin cậy gợi ý: anthropics/skills (Anthropic chính thức).</div><div id="ib"></div></div>
  <div style="margin-top:14px"><input class="search" id="q" placeholder="Tìm kỹ năng..."><div id="n" class="hint"></div><div class="grid g3 sk2" id="lst"></div><div class="card" id="det" style="margin-top:12px;display:none"></div></div>`;
  let L = []; const draw = async () => { L = await api('/api/skills'); show(); };
  const show = () => { const q = $('#q').value.toLowerCase(); const l = L.filter(s => (s.name + s.desc).toLowerCase().includes(q)); $('#n').textContent = `${l.length}/${L.length} kỹ năng`; $('#lst').innerHTML = l.map((s, i) => `<div class="skc ${act.includes(s.path) ? 'on' : ''}" data-i="${L.indexOf(s)}"><b>${esc(s.name)}</b> <span class="tag">${esc(s.origin)}</span><small>${esc(s.desc)}</small></div>`).join(''); $$('.skc', el).forEach(c => c.onclick = guard(async () => { const s = L[+c.dataset.i]; const t = (await api('/api/skill?path=' + encodeURIComponent(s.path))).text; $('#det').style.display = 'block'; $('#det').innerHTML = `<div class="row" style="justify-content:space-between"><h3>${esc(s.name)}</h3><button class="btn sm" id="tg">${act.includes(s.path) ? 'Bỏ chọn' : 'Chọn dùng'}</button></div><div class="hint">${esc(s.path)}</div><pre class="ptx" style="max-height:340px">${esc(t)}</pre>`; $('#tg').onclick = guard(async () => { const i = act.indexOf(s.path); i >= 0 ? act.splice(i, 1) : act.push(s.path); await kvSet('skill_active', act); show(); $('#tg').textContent = act.includes(s.path) ? 'Bỏ chọn' : 'Chọn dùng'; }); })); };
  $('#q').oninput = show; draw();
  jobBtn($('#imp'), '/api/skill_import', () => $('#rp').value.trim() ? { repo: $('#rp').value.trim() } : (toast('Nhập chủ/repo', true), null), $('#ib'), draw);
};

PAGES.viec = async el => {
  el.innerHTML = H('Việc', 'Mọi tác vụ đã chạy (tự cập nhật)') + '<div class="card"><table><thead><tr><th>Loại</th><th>Trạng thái</th><th>Bước</th><th>Thời gian</th><th>Kết quả</th></tr></thead><tbody id="tb"></tbody></table></div>';
  const draw = async () => { if (!$('#tb')) return clearInterval(iv); const j = await api('/api/jobs'); $('#tb').innerHTML = j.map(x => `<tr><td>${esc(x.kind)}</td><td><span class="tag ${x.status === 'error' ? 'r' : ''}">${x.status}</span></td><td>${esc(x.step)}</td><td>${x.secs}s</td><td>${x.outputs.map(o => `<a href="/files/${o}" target="_blank" style="color:var(--accent-ink)">${esc(o.split('/').pop())}</a>`).join(', ')}</td></tr>`).join('') || '<tr><td colspan=5 class="empty">Chưa có việc nào</td></tr>'; };
  const iv = setInterval(draw, 3000); draw();
};

const AGENT0 = [
  { name: 'Biên kịch video ngắn', role: 'Bạn là biên kịch video ngắn tiếng Việt. Viết hook 3 giây đầu, mỗi câu ngắn, có CTA cuối.', skills: [] },
  { name: 'Biên tập caption', role: 'Bạn chỉnh sửa phụ đề: ngắn gọn, đúng chính tả, mỗi dòng tối đa 42 ký tự.', skills: [] },
  { name: 'Dịch thuật', role: 'Bạn dịch nội dung video sang ngôn ngữ được yêu cầu, giữ giọng điệu tự nhiên.', skills: [] }];
async function runAgent(a, task) {
  let sys = a.role; for (const p of a.skills || []) { try { sys += '\n\n[Kỹ năng]\n' + (await api('/api/skill?path=' + encodeURIComponent(p))).text.slice(0, 3000); } catch (e) { } }
  return llmAsk(task, sys);
}
PAGES.cs = async el => {
  const A = await kvGet('agents', AGENT0); const sk = await api('/api/skills');
  el.innerHTML = H('Cộng sự', 'Trợ lý chuyên biệt: vai trò + kỹ năng gắn kèm. Chạy bằng model bạn đã nối') + `<div class="row" style="margin-bottom:12px"><button class="btn" id="add">+ Tạo cộng sự</button></div><div class="grid g2">${A.map((a, i) => `<div class="card"><div class="row"><div class="av">${esc(a.name[0])}</div><div style="flex:1"><input type="text" data-n="${i}" value="${esc(a.name)}" style="width:100%;font-weight:700"></div><button class="btn ghost sm" data-d="${i}">Xoá</button></div><div class="fld"><label>Vai trò (system prompt)</label><textarea data-r="${i}" style="min-height:80px">${esc(a.role)}</textarea></div><div class="fld"><label>Gắn kỹ năng</label><select data-s="${i}"><option value="">+ thêm kỹ năng...</option>${sk.map(s => `<option value="${esc(s.path)}">${esc(s.name)}</option>`).join('')}</select><div class="pill">${(a.skills || []).map(p => `<span>${esc(p.split('/').slice(-2)[0])} <b data-rs="${i}|${esc(p)}" style="cursor:pointer">✕</b></span>`).join('')}</div></div><div class="fld"><label>Giao việc</label><textarea data-t="${i}" style="min-height:60px" placeholder="VD: Viết kịch bản 30s về..."></textarea></div><button class="btn sm" data-run="${i}">Chạy</button><div class="ptx" data-o="${i}" style="max-height:260px;color:var(--text2)"></div></div>`).join('')}</div>`;
  const save = () => kvSet('agents', A);
  $('#add').onclick = async () => { A.push({ name: 'Cộng sự mới', role: 'Mô tả vai trò...', skills: [] }); await save(); PAGES.cs(el); };
  $$('[data-d]', el).forEach(b => b.onclick = async () => { A.splice(+b.dataset.d, 1); await save(); PAGES.cs(el); });
  $$('[data-n]', el).forEach(i => i.onchange = () => { A[+i.dataset.n].name = i.value; save(); });
  $$('[data-r]', el).forEach(i => i.onchange = () => { A[+i.dataset.r].role = i.value; save(); });
  $$('[data-s]', el).forEach(s => s.onchange = async () => { if (s.value) { A[+s.dataset.s].skills.push(s.value); await save(); PAGES.cs(el); } });
  $$('[data-rs]', el).forEach(b => b.onclick = async () => { const [i, p] = b.dataset.rs.split('|'); A[+i].skills = A[+i].skills.filter(x => x !== p); await save(); PAGES.cs(el); });
  $$('[data-run]', el).forEach(b => b.onclick = guard(async () => { const i = +b.dataset.run; const t = $(`[data-t="${i}"]`).value.trim(); if (!t) return toast('Nhập việc cần giao', true); const o = $(`[data-o="${i}"]`); o.textContent = 'Đang chạy...'; b.disabled = true; try { o.textContent = await runAgent(A[i], t); } catch (e) { o.textContent = ''; throw e; } finally { b.disabled = false; } }));
};

const WF0 = [{ name: 'Ý tưởng → Kịch bản → Caption', steps: [{ agent: 'Biên kịch video ngắn', task: 'Viết kịch bản video 30 giây về: {{input}}' }, { agent: 'Biên tập caption', task: 'Chuyển kịch bản sau thành các dòng phụ đề ngắn:\n{{prev}}' }] }];
PAGES.qt = async el => {
  const W = await kvGet('workflows', WF0); const A = await kvGet('agents', AGENT0);
  el.innerHTML = H('Quy trình', 'Chuỗi bước, mỗi bước giao cho một cộng sự. {{input}} là đầu vào, {{prev}} là kết quả bước trước') + `<div class="row" style="margin-bottom:12px"><button class="btn" id="add">+ Quy trình mới</button></div>${W.map((w, i) => `<div class="card" style="margin-bottom:14px"><div class="row"><input type="text" data-wn="${i}" value="${esc(w.name)}" style="flex:1;font-weight:700"><button class="btn ghost sm" data-wd="${i}">Xoá</button></div>${w.steps.map((s, k) => `<div class="row" style="margin-top:8px"><b>${k + 1}</b><select data-sa="${i}|${k}">${A.map(a => `<option ${a.name === s.agent ? 'selected' : ''}>${esc(a.name)}</option>`).join('')}</select><input type="text" data-st="${i}|${k}" value="${esc(s.task)}" style="flex:1"><button class="btn ghost sm" data-sd="${i}|${k}">✕</button></div>`).join('')}<div class="row" style="margin-top:10px"><button class="btn ghost sm" data-sadd="${i}">+ Bước</button></div><div class="fld"><label>Đầu vào</label><input type="text" data-in="${i}"></div><button class="btn sm" data-run="${i}">Chạy</button><div class="ptx" data-o="${i}" style="max-height:340px;color:var(--text2)"></div></div>`).join('')}`;
  const save = () => kvSet('workflows', W);
  $('#add').onclick = async () => { W.push({ name: 'Quy trình mới', steps: [{ agent: A[0].name, task: '{{input}}' }] }); await save(); PAGES.qt(el); };
  $$('[data-wd]', el).forEach(b => b.onclick = async () => { W.splice(+b.dataset.wd, 1); await save(); PAGES.qt(el); });
  $$('[data-wn]', el).forEach(i => i.onchange = () => { W[+i.dataset.wn].name = i.value; save(); });
  $$('[data-sa]', el).forEach(i => i.onchange = () => { const [a, k] = i.dataset.sa.split('|'); W[+a].steps[+k].agent = i.value; save(); });
  $$('[data-st]', el).forEach(i => i.onchange = () => { const [a, k] = i.dataset.st.split('|'); W[+a].steps[+k].task = i.value; save(); });
  $$('[data-sd]', el).forEach(b => b.onclick = async () => { const [a, k] = b.dataset.sd.split('|'); W[+a].steps.splice(+k, 1); await save(); PAGES.qt(el); });
  $$('[data-sadd]', el).forEach(b => b.onclick = async () => { W[+b.dataset.sadd].steps.push({ agent: A[0].name, task: '{{prev}}' }); await save(); PAGES.qt(el); });
  $$('[data-run]', el).forEach(b => b.onclick = guard(async () => { const i = +b.dataset.run; const o = $(`[data-o="${i}"]`); const inp = $(`[data-in="${i}"]`).value; let prev = '', log = ''; b.disabled = true; try { for (const [k, s] of W[i].steps.entries()) { const ag = A.find(a => a.name === s.agent) || A[0]; o.textContent = log + `\n⏳ Bước ${k + 1}: ${ag.name}...`; prev = await runAgent(ag, s.task.replace(/{{input}}/g, inp).replace(/{{prev}}/g, prev)); log += `\n=== Bước ${k + 1} · ${ag.name} ===\n${prev}\n`; } o.textContent = log; } catch (e) { o.textContent = log; throw e; } finally { b.disabled = false; } }));
};

const INSTALL = { 'ffmpeg': 'ffmpeg', 'yt-dlp': 'yt-dlp', 'whisper-cli': 'whisper-cpp', 'whisper-model': 'whisper-model', 'node': 'node', 'remotion': 'remotion', 'blender': 'blender', 'edge-tts': 'edge-tts' };
const WHY = { 'ffmpeg': 'Cắt, ghép, lọc hình/tiếng, chèn phụ đề', 'yt-dlp': 'Tải video từ link', 'whisper-cli': 'Phiên âm giọng nói (whisper.cpp)', 'whisper-model': 'Mô hình Whisper small (~460MB)', 'node': 'Chạy Remotion', 'remotion': 'Dựng hoạt hình từ code (React)', 'blender': 'Dựng 3D (tuỳ chọn)', 'edge-tts': 'Giọng đọc Việt miễn phí', 'libass': 'Đi kèm ffmpeg, cần cho phụ đề' };
PAGES.caidatcc = async el => {
  const d = await api('/api/doctor');
  el.innerHTML = H('Công cụ', 'Trạng thái từng công cụ; thiếu thì bấm Cài (hoặc chạy ./install.sh)') + `<div class="card"><table><thead><tr><th>Công cụ</th><th>Dùng để</th><th>Trạng thái</th><th></th></tr></thead><tbody>${Object.entries(d.tools).map(([k, v]) => `<tr><td><b>${k}</b></td><td>${esc(WHY[k] || '')}</td><td><span class="stt ${v.ok ? 'ok' : 'no'}"></span>${v.ok ? esc(v.info || 'đã cài') : 'chưa cài' + (v.need ? '' : ' (tuỳ chọn)')}</td><td>${!v.ok && INSTALL[k] ? `<button class="btn sm" data-i="${INSTALL[k]}">Cài</button>` : ''}</td></tr>`).join('')}</tbody></table><div id="box"></div></div><div class="hint">Cài tự động dùng Homebrew (macOS). Trên Linux/Windows hãy chạy lệnh tương ứng trong README.</div>`;
  $$('[data-i]', el).forEach(b => b.onclick = guard(async () => { b.disabled = true; const j = await runJob('/api/install', { tool: b.dataset.i }, $('#box')); if (j.status === 'done') PAGES.caidatcc(el); else b.disabled = false; }));
};

const PROV = [['anthropic', 'Anthropic (Claude)', 'claude-sonnet-5-5'], ['openai', 'OpenAI', 'gpt-4o-mini'], ['gemini', 'Google Gemini', 'gemini-2.0-flash'], ['openrouter', 'OpenRouter', 'openai/gpt-4o-mini'], ['groq', 'Groq', 'llama-3.3-70b-versatile'], ['deepseek', 'DeepSeek', 'deepseek-chat'], ['ollama', 'Ollama (chạy trên máy, không cần khoá)', 'llama3.1']];
PAGES.ketnoi = async el => {
  const c = await api('/api/config'); const all = [...PROV.map(p => [p[0], p[1]]), ['fal', 'fal.ai (sinh video AI)']];
  el.innerHTML = H('Kết nối', 'Khoá API lưu trên máy bạn tại ~/.videofactory/config.json (chmod 600), không bao giờ lên GitHub') + `<div class="grid g2">${all.map(([k, n]) => `<div class="card"><div class="row" style="justify-content:space-between"><b>${n}</b><span class="tag">${c.keys[k] ? '✔ đã lưu khoá' : (k === 'ollama' ? 'không cần khoá' : 'chưa có khoá')}</span></div>${k === 'ollama' ? '' : `<div class="fld"><label>Dán khoá API</label><input type="password" data-k="${k}" placeholder="${c.keys[k] ? '•••••• (nhập để thay)' : 'sk-...'}"></div><button class="btn sm" data-s="${k}">Lưu khoá</button>`}</div>`).join('')}</div>`;
  $$('[data-s]', el).forEach(b => b.onclick = guard(async () => { const k = b.dataset.s, v = $(`[data-k="${k}"]`).value.trim(); if (!v) return toast('Dán khoá trước', true); await api('/api/config', { key_for: k, key: v }); toast('Đã lưu khoá ' + k); PAGES.ketnoi(el); }));
};

PAGES.model = async el => {
  const c = await api('/api/config');
  el.innerHTML = H('Cổng Model', 'Chọn model dùng cho AI viết kịch bản, dịch, cộng sự, quy trình') + `<div class="grid g3">${PROV.map(p => `<div class="card click ${c.provider === p[0] ? 'on' : ''}" data-p="${p[0]}" style="${c.provider === p[0] ? 'border-color:var(--accent)' : ''}"><b>${p[1]}</b><div class="hint">mặc định: ${p[2]}</div><div class="hint">${c.keys[p[0]] || p[0] === 'ollama' ? '✔ sẵn sàng' : '⚠ chưa có khoá (vào Kết nối)'}</div>${c.provider === p[0] ? '<span class="tag" style="margin-top:8px">đang dùng</span>' : '<button class="btn sm" style="margin-top:8px">Chọn</button>'}</div>`).join('')}</div>
  <div class="card" style="margin-top:14px"><div class="fld"><label>Tên model (để trống = mặc định của nhà cung cấp)</label><input type="text" id="mn" value="${esc(c.model)}"></div><div class="row"><button class="btn" id="sv">Lưu</button><button class="btn ghost" id="ts">Thử gọi model</button></div><div id="tb" class="ptx" style="max-height:none"></div></div>`;
  $$('[data-p]', el).forEach(d => d.onclick = guard(async () => { await api('/api/config', { provider: d.dataset.p, model: '' }); PAGES.model(el); }));
  $('#sv').onclick = guard(async () => { await api('/api/config', { model: $('#mn').value }); toast('Đã lưu'); });
  $('#ts').onclick = guard(async () => { $('#tb').textContent = 'Đang gọi...'; try { $('#tb').textContent = '✔ ' + (await api('/api/llm', { prompt: 'Trả lời đúng một từ: OK', system: '' })).text.slice(0, 200); } catch (e) { $('#tb').textContent = '✘ ' + e.message; } });
};

PAGES.brain = async el => {
  const B = await kvGet('brains', []); const act = await kvGet('brain_active', '');
  el.innerHTML = H('Bộ Não', 'Kiến thức thương hiệu (giọng văn, sản phẩm, quy tắc). Bộ não đang chọn được nạp vào mọi lần AI chạy') + `<div class="card"><div class="fld"><label>Tên bộ não</label><input type="text" id="bn" placeholder="VD: Thương hiệu của tôi"></div><div class="fld"><label>Nội dung</label><textarea id="bt" placeholder="Giọng văn, đối tượng khách, từ nên/không nên dùng..."></textarea></div><button class="btn" id="add">+ Bộ não mới</button></div><div class="grid g2" style="margin-top:14px">${B.map((b, i) => `<div class="card ${act === b.name ? 'on' : ''}" style="${act === b.name ? 'border-color:var(--accent)' : ''}"><div class="row" style="justify-content:space-between"><b>${esc(b.name)}</b>${act === b.name ? '<span class="tag">đang dùng</span>' : `<button class="btn sm" data-a="${i}">Dùng</button>`}</div><div class="ptx">${esc(b.text)}</div><button class="btn ghost sm" data-d="${i}" style="margin-top:8px">Xoá</button></div>`).join('') || '<div class="empty">Chưa có bộ não nào</div>'}</div>`;
  $('#add').onclick = guard(async () => { const n = $('#bn').value.trim(); if (!n) return toast('Nhập tên', true); B.push({ name: n, text: $('#bt').value }); await kvSet('brains', B); if (!act) await kvSet('brain_active', n); PAGES.brain(el); });
  $$('[data-a]', el).forEach(b => b.onclick = async () => { await kvSet('brain_active', B[+b.dataset.a].name); PAGES.brain(el); });
  $$('[data-d]', el).forEach(b => b.onclick = async () => { B.splice(+b.dataset.d, 1); await kvSet('brains', B); PAGES.brain(el); });
};

PAGES.taikhoan = async el => {
  const a = await kvGet('account', {});
  el.innerHTML = H('Tài khoản', 'Thông tin cá nhân lưu cục bộ trên máy') + `<div class="card"><div class="fld"><label>Tên</label><input type="text" id="n" value="${esc(a.name || '')}"></div><div class="fld"><label>Thương hiệu / kênh</label><input type="text" id="b" value="${esc(a.brand || '')}"></div><button class="btn" id="sv">Lưu</button></div>`;
  $('#sv').onclick = guard(async () => { await kvSet('account', { name: $('#n').value, brand: $('#b').value }); toast('Đã lưu'); });
};

PAGES.caidat = async el => {
  const s = await kvGet('settings', {}); const d = await api('/api/doctor');
  el.innerHTML = H('Cài đặt', '') + `<div class="card"><div class="kv"><div>Giao diện sáng/tối<small>Cũng có nút ở thanh bên</small></div><button class="btn ghost" id="th">Đổi</button></div><div class="kv"><div>Khung hình mặc định<small>Dùng cho Hoạt hình</small></div><select id="fm"><option>9:16</option><option>16:9</option><option>1:1</option></select></div><div class="kv"><div>Công cụ giọng mặc định</div><select id="en"><option value="edge">Edge TTS</option><option value="say">macOS say</option><option value="openai">OpenAI</option></select></div><div class="kv"><div>Thư mục làm việc<small>${esc(d.workspace)}</small></div></div><div class="kv"><div>Phiên bản<small>v${esc(d.version)}</small></div></div><button class="btn" id="sv" style="margin-top:12px">Lưu</button></div>`;
  $('#fm').value = s.fmt || '9:16'; $('#en').value = s.engine || 'edge'; $('#th').onclick = () => $('#themeBtn').click();
  $('#sv').onclick = guard(async () => { await kvSet('settings', { fmt: $('#fm').value, engine: $('#en').value }); toast('Đã lưu'); });
};

PAGES.macdinh = async el => {
  const dflt = await kvGet('defaults', { cut_silence: true, audio_clean: true, bright: true, sharp: true, denoise: false, smooth: false, burn_captions: false });
  const N = { cut_silence: 'Cắt đoạn lặng', denoise: 'Giảm nhiễu hình', bright: 'Tăng sáng/màu', smooth: 'Làm mịn da', sharp: 'Làm nét', audio_clean: 'Khử ồn + chuẩn âm lượng', burn_captions: 'Chèn phụ đề' };
  el.innerHTML = H('Mặc định xưởng', 'Công tắc bật sẵn khi vào "Source thật"') + `<div class="card"><div class="sw">${Object.entries(N).map(([k, n]) => `<div class="tg ${dflt[k] ? 'on' : ''}" data-o="${k}">${n}</div>`).join('')}</div><button class="btn" id="sv" style="margin-top:14px">Lưu</button></div>`;
  $$('.tg', el).forEach(t => t.onclick = () => t.classList.toggle('on'));
  $('#sv').onclick = guard(async () => { await kvSet('defaults', Object.fromEntries($$('.tg', el).map(t => [t.dataset.o, t.classList.contains('on')]))); toast('Đã lưu mặc định'); });
};

/* ============ điều hướng ============ */
async function render() {
  const id = (location.hash || '#tongquan').slice(1); const f = PAGES[id] || PAGES.tongquan;
  $$('.nav').forEach(n => n.classList.toggle('on', n.dataset.p === id));
  const m = $('#main'); m.innerHTML = '<div class="hint">Đang tải...</div>';
  try { await f(m); } catch (e) { m.innerHTML = `<div class="note">Lỗi tải trang: ${esc(e.message)}</div>`; }
  m.scrollTop = 0;
}
$$('.nav').forEach(n => n.onclick = () => go(n.dataset.p));
window.addEventListener('hashchange', render);
const applyTheme = t => { document.documentElement.dataset.theme = t; localStorage.vfTheme = t; };
applyTheme(localStorage.vfTheme || 'dark');
$('#themeBtn').onclick = () => applyTheme(document.documentElement.dataset.theme === 'light' ? 'dark' : 'light');
loadFiles().then(render);
