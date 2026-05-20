const API = 'http://127.0.0.1:8000';
const LAYOUTS = ['right','left','full-bg','top','collage'];
const TEMPLATE_MAP = {dark:'dark',light:'light',ocean:'ocean',forest:'forest',sunset:'sunset',royal:'royal'};
const TEMPLATE_COLORS = {
  dark:   {bg:'#0a0a0f', accent:'#6c63ff', text:'#f0f0f8'},
  light:  {bg:'#f8fafc', accent:'#6366f1', text:'#0f172a'},
  ocean:  {bg:'#07243f', accent:'#0ea5e9', text:'#e0f2fe'},
  forest: {bg:'#052e16', accent:'#22c55e', text:'#dcfce7'},
  sunset: {bg:'#450a0a', accent:'#f97316', text:'#ffedd5'},
  royal:  {bg:'#2e1065', accent:'#a855f7', text:'#f3e8ff'},
};
const ICONS = {ai:'🤖',artificial:'🧠',machine:'⚙️',data:'📊',future:'🚀',history:'📜',learn:'📚',deep:'🔬',neural:'🕸️',vision:'👁️',language:'💬',model:'🏗️',computer:'💻',robot:'🦾',science:'🔭',business:'💼',health:'❤️',climate:'🌍',energy:'⚡',space:'🌌',default:'✦'};

let currentSlides = [];
let selectedTemplate = 'dark';
let selectedCount = 8;
let selectedLang = 'en';
let editingIndex = -1;
let dragSrcIndex = -1;

const LANG_PROMPTS = {
  en: 'English',
  ru: 'Russian (русский язык)',
  kz: 'Kazakh (қазақ тілі)'
};

// ── INIT ──────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  // Check if coming from wizard
  const wizardSettings = sessionStorage.getItem('wizardSettings');
  const shouldGenerate = new URLSearchParams(window.location.search).get('generate');
  if (wizardSettings && shouldGenerate) {
    sessionStorage.removeItem('wizardSettings');
    const ws = JSON.parse(wizardSettings);
    // Apply settings
    selectedTemplate = ws.template || 'dark';
    selectedCount = ws.count || 8;
    selectedLang = ws.language || 'English';
    document.getElementById('inputText').value = ws.topic || '';
    // Apply template selection UI
    document.querySelectorAll('.template-option').forEach(o => o.classList.remove('selected'));
    const tmplEl = document.querySelector('.t-'+selectedTemplate);
    if (tmplEl) tmplEl.classList.add('selected');
    // Show app page and auto-generate
    showPage('app');
    setTimeout(() => generatePreviewWithSettings(ws), 300);
    return;
  }
  updateNav();
  loadHistory();
  if (sessionStorage.getItem('justLoggedIn')) {
    sessionStorage.removeItem('justLoggedIn');
    showPage('app');
  }
});

function updateNav() {
  const token = localStorage.getItem('token');
  ['navLogin','navLogout','navProjects'].forEach(id => {
    const el = document.getElementById(id);
    if (!el) return;
    if (id === 'navLogin') el.style.display = token ? 'none' : '';
    else el.style.display = token ? '' : 'none';
  });
}

function showPage(name) {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  const t = document.getElementById('page-' + name);
  if (t) { t.classList.add('active'); window.scrollTo(0,0); }
  if (name === 'projects') loadProjects();
}

// ── TOAST ─────────────────────────────────────────────
function toast(msg, type='success') {
  const c = document.getElementById('toast-container');
  if (!c) return;
  const t = document.createElement('div');
  t.className = `toast ${type}`;
  t.innerHTML = `<span>${type==='success'?'✓':'✕'}</span> ${msg}`;
  c.appendChild(t);
  setTimeout(() => t.remove(), 3500);
}

// ── SETTINGS ──────────────────────────────────────────
function setCount(n, el) {
  selectedCount = n;
  document.querySelectorAll('.count-btn').forEach(b => b.classList.remove('active'));
  el.classList.add('active');
}

function setLang(lang, el) {
  selectedLang = lang;
  document.querySelectorAll('.lang-btn').forEach(b => b.classList.remove('active'));
  el.classList.add('active');
}

function selectTemplate(name, el) {
  selectedTemplate = name;
  document.querySelectorAll('.template-option').forEach(o => o.classList.remove('selected'));
  el.classList.add('selected');
}

// ── TEMPLATE PREVIEW TOOLTIP ──────────────────────────
function previewTemplate(name) {
  const c = TEMPLATE_COLORS[name];
  const tip = document.getElementById('templateTooltip');
  if (!tip) return;
  tip.style.display = 'block';
  tip.innerHTML = `
    <div class="tip-slide" style="background:${c.bg};border:1px solid ${c.accent}33">
      <div class="tip-bar" style="background:${c.accent}"></div>
      <div class="tip-title" style="color:${c.text}">Slide Title</div>
      <div class="tip-line" style="background:${c.accent}"></div>
      <div class="tip-bullet" style="color:${c.text}88"><span style="color:${c.accent}">▸</span> Bullet point one</div>
      <div class="tip-bullet" style="color:${c.text}88"><span style="color:${c.accent}">▸</span> Bullet point two</div>
      <div class="tip-img" style="background:${c.accent}22;border:1px solid ${c.accent}33"></div>
    </div>
  `;
}

function clearTemplatePreview() {
  const tip = document.getElementById('templateTooltip');
  if (tip) tip.style.display = 'none';
}

// ── PROGRESS BAR ──────────────────────────────────────
function startProgress() {
  document.getElementById('genProgress').style.display = 'block';
  let pct = 0;
  const steps = [
    {p:15, t:'Analyzing text...'},
    {p:35, t:'Creating structure...'},
    {p:60, t:'Generating slides...'},
    {p:80, t:'Fetching images...'},
    {p:95, t:'Almost done...'},
  ];
  let step = 0;
  const interval = setInterval(() => {
    if (step < steps.length) {
      pct = steps[step].p;
      document.getElementById('progressText').textContent = steps[step].t;
      document.getElementById('progressPct').textContent = pct + '%';
      document.getElementById('progressFill').style.width = pct + '%';
      step++;
    }
  }, 600);
  return interval;
}

function stopProgress(interval) {
  clearInterval(interval);
  document.getElementById('progressFill').style.width = '100%';
  document.getElementById('progressPct').textContent = '100%';
  document.getElementById('progressText').textContent = 'Done!';
  setTimeout(() => { document.getElementById('genProgress').style.display = 'none'; }, 800);
}

// ── HISTORY ───────────────────────────────────────────
function saveToHistory(text, slides) {
  const history = JSON.parse(localStorage.getItem('slideHistory') || '[]');
  history.unshift({ text: text.slice(0, 60), slides, time: Date.now() });
  localStorage.setItem('slideHistory', JSON.stringify(history.slice(0, 5)));
  renderHistory();
}

function loadHistory() {
  renderHistory();
}

function renderHistory() {
  const card = document.getElementById('historyCard');
  const list = document.getElementById('historyList');
  if (!card || !list) return;
  const history = JSON.parse(localStorage.getItem('slideHistory') || '[]');
  if (!history.length) { card.style.display = 'none'; return; }
  card.style.display = '';
  list.innerHTML = history.map((h, i) => `
    <div class="history-item" onclick="loadFromHistory(${i})">
      <div class="history-title">${h.text}${h.text.length >= 60 ? '…' : ''}</div>
      <div class="history-meta">${h.slides.length} slides · ${timeAgo(h.time)}</div>
    </div>
  `).join('');
}

function loadFromHistory(i) {
  const history = JSON.parse(localStorage.getItem('slideHistory') || '[]');
  if (!history[i]) return;
  currentSlides = history[i].slides;
  renderSlides(currentSlides);
  updateSlideCount();
  document.getElementById('actionsCard').style.display = '';
  document.getElementById('dragHint').style.display = '';
  toast('Loaded from history');
}

function timeAgo(ts) {
  const diff = Date.now() - ts;
  const m = Math.floor(diff / 60000);
  if (m < 1) return 'just now';
  if (m < 60) return `${m}m ago`;
  const h = Math.floor(m / 60);
  if (h < 24) return `${h}h ago`;
  return `${Math.floor(h/24)}d ago`;
}

// ── AUTH ──────────────────────────────────────────────
async function register() {
  const username = document.getElementById('username').value.trim();
  const password = document.getElementById('password').value;
  if (!username || !password) return toast('Fill in all fields', 'error');
  const btn = document.querySelector('button');
  btn.disabled=true; btn.innerHTML='<span class="spinner"></span> Creating...';
  try {
    const res = await fetch(`${API}/auth/register`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username,password})});
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail||'Registration failed');
    toast('Account created! Redirecting...');
    setTimeout(() => window.location.href='login.html', 1200);
  } catch(e) { toast(e.message,'error'); btn.disabled=false; btn.innerHTML='Create account'; }
}

async function login() {
  const username = document.getElementById('username').value.trim();
  const password = document.getElementById('password').value;
  if (!username || !password) return toast('Fill in all fields', 'error');
  const btn = document.querySelector('button');
  btn.disabled=true; btn.innerHTML='<span class="spinner"></span> Signing in...';
  try {
    const res = await fetch(`${API}/auth/login`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username,password})});
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail||'Login failed');
    localStorage.setItem('token', data.token);
    sessionStorage.setItem('justLoggedIn','1');
    toast('Welcome back!');
    setTimeout(() => window.location.href='index.html', 1000);
  } catch(e) { toast(e.message,'error'); btn.disabled=false; btn.innerHTML='Sign in'; }
}

function logout() {
  localStorage.removeItem('token');
  updateNav();
  showPage('home');
  toast('Logged out');
}

// ── GENERATE ──────────────────────────────────────────
async function generatePreview() {
  const text = document.getElementById('inputText').value.trim();
  if (!text) return toast('Enter some text first', 'error');

  const btn = document.getElementById('previewBtn');
  btn.disabled=true; btn.innerHTML='<span class="spinner"></span> Generating...';
  document.getElementById('loadingBar').style.display='block';
  document.getElementById('slidesContainer').innerHTML='';

  const interval = startProgress();

  try {
    const langName = LANG_PROMPTS[selectedLang];
    const res = await fetch(`${API}/presentation/preview`,{
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({ text, slide_count: selectedCount, language: langName })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail||'Generation failed');
    currentSlides = data;
    renderSlides(data);
    updateSlideCount();
    document.getElementById('actionsCard').style.display='';
    document.getElementById('dragHint').style.display='';
    saveToHistory(text, data);
    toast(`${data.length} slides generated!`);
  } catch(e) {
    toast(e.message,'error');
    document.getElementById('slidesContainer').innerHTML=`<div class="empty-state"><div class="empty-icon">⚠️</div><h3>Generation failed</h3><p>${e.message}</p></div>`;
  } finally {
    stopProgress(interval);
    btn.disabled=false; btn.innerHTML='Generate Slides';
    document.getElementById('loadingBar').style.display='none';
  }
}

function updateSlideCount() {
  const badge = document.getElementById('slideCountBadge');
  const num = document.getElementById('slideCountNum');
  if (badge && num) { num.textContent = currentSlides.length; badge.style.display=''; }
}

// ── RENDER ────────────────────────────────────────────
function getIcon(title) {
  const t = title.toLowerCase();
  for (const [k,v] of Object.entries(ICONS)) if (k!=='default' && t.includes(k)) return v;
  return ICONS.default;
}

function renderSlides(slides) {
  const container = document.getElementById('slidesContainer');
  container.innerHTML='';
  slides.forEach((slide, i) => {
    const layout = LAYOUTS[i % LAYOUTS.length];
    container.appendChild(createSlideCard(slide, i, layout));
  });
}

function createSlideCard(slide, i, layout) {
  const el = document.createElement('div');
  el.className='slide-card';
  el.dataset.index=i;
  el.style.animationDelay=`${i*0.05}s`;
  el.draggable=true;

  el.addEventListener('dragstart', e => { dragSrcIndex=i; el.classList.add('dragging'); e.dataTransfer.effectAllowed='move'; });
  el.addEventListener('dragend', () => el.classList.remove('dragging'));
  el.addEventListener('dragover', e => { e.preventDefault(); el.classList.add('drag-over'); });
  el.addEventListener('dragleave', () => el.classList.remove('drag-over'));
  el.addEventListener('drop', e => {
    e.preventDefault(); el.classList.remove('drag-over');
    const target = parseInt(el.dataset.index);
    if (dragSrcIndex !== target) {
      const moved = currentSlides.splice(dragSrcIndex,1)[0];
      currentSlides.splice(target,0,moved);
      renderSlides(currentSlides);
      toast('Slide reordered');
    }
  });

  const imgHTML = slide.image
    ? `<div class="slide-img slide-img-${layout}"><img src="${slide.image}" alt="" onerror="this.parentElement.style.display='none'"/></div>`
    : `<div class="slide-img slide-img-${layout} slide-icon-placeholder">${getIcon(slide.title)}</div>`;

  const bulletsHTML = (slide.bullets||[]).map(b=>`<li><span class="bullet-dot">▸</span>${b}</li>`).join('');

  el.innerHTML=`
    <div class="slide-card-inner layout-${layout}">
      ${imgHTML}
      <div class="slide-content">
        <div class="slide-header">
          <div class="slide-number">${i+1}</div>
          <div class="slide-title-text">${slide.title}</div>
        </div>
        <ul class="slide-bullets">${bulletsHTML}</ul>
      </div>
      <div class="slide-actions">
        <button class="action-btn" onclick="openEdit(${i})">✏️ Edit</button>
        <button class="action-btn" onclick="duplicateSlide(${i})">⧉ Copy</button>
        <button class="action-btn" onclick="moveSlide(${i},-1)" ${i===0?'disabled':''}>↑</button>
        <button class="action-btn" onclick="moveSlide(${i},1)" ${i===currentSlides.length-1?'disabled':''}>↓</button>
        <button class="action-btn danger" onclick="deleteSlide(${i})">🗑</button>
      </div>
    </div>`;
  return el;
}

// ── SLIDE MANAGEMENT ──────────────────────────────────
function moveSlide(index, dir) {
  const ni = index + dir;
  if (ni < 0 || ni >= currentSlides.length) return;
  [currentSlides[index], currentSlides[ni]] = [currentSlides[ni], currentSlides[index]];
  renderSlides(currentSlides);
}

function deleteSlide(index) {
  if (currentSlides.length <= 1) return toast('Cannot delete the only slide','error');
  currentSlides.splice(index, 1);
  renderSlides(currentSlides);
  updateSlideCount();
  toast('Slide deleted');
}

function duplicateSlide(index) {
  const copy = JSON.parse(JSON.stringify(currentSlides[index]));
  copy.title += ' (copy)';
  currentSlides.splice(index + 1, 0, copy);
  renderSlides(currentSlides);
  updateSlideCount();
  toast('Slide duplicated');
}

function duplicateLastSlide() {
  if (!currentSlides.length) return toast('No slides to duplicate','error');
  duplicateSlide(currentSlides.length - 1);
}

function addSlide() {
  currentSlides.push({title:'New Slide', bullets:['Add your content here'], image:null});
  renderSlides(currentSlides);
  updateSlideCount();
  openEdit(currentSlides.length - 1);
}

// ── EDIT MODAL ────────────────────────────────────────
function openEdit(index) {
  editingIndex = index;
  const s = currentSlides[index];
  document.getElementById('editTitle').value = s.title;
  document.getElementById('editBullets').value = (s.bullets||[]).join('\n');
  document.getElementById('editModal').classList.add('active');
}

function closeEditModal() {
  document.getElementById('editModal').classList.remove('active');
  editingIndex = -1;
}

function closeModal(e) { if (e.target.id==='editModal') closeEditModal(); }

function saveEdit() {
  if (editingIndex < 0) return;
  const title = document.getElementById('editTitle').value.trim();
  const bullets = document.getElementById('editBullets').value.split('\n').map(l=>l.trim()).filter(Boolean);
  if (!title) return toast('Title cannot be empty','error');
  currentSlides[editingIndex].title = title;
  currentSlides[editingIndex].bullets = bullets;
  closeEditModal();
  renderSlides(currentSlides);
  toast('Slide updated');
}

// ── EXPORT ────────────────────────────────────────────
async function exportPPT() {
  if (!currentSlides.length) return toast('Generate slides first','error');
  const btn = document.querySelector('[onclick="exportPPT()"]');
  btn.disabled=true; btn.innerHTML='<span class="spinner"></span> Exporting...';
  try {
    const res = await fetch(`${API}/presentation/export`,{
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({slides:currentSlides, template:TEMPLATE_MAP[selectedTemplate]||'dark'})
    });
    if (!res.ok) { const e=await res.json(); throw new Error(e.detail||'Export failed'); }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href=url; a.download='presentation.pptx'; a.click();
    URL.revokeObjectURL(url);
    toast('Download started!');
  } catch(e) { toast(e.message,'error'); }
  finally { btn.disabled=false; btn.innerHTML='↓ Export .pptx'; }
}

// ── SAVE PROJECT ──────────────────────────────────────
async function saveProject() {
  const token = localStorage.getItem('token');
  if (!token) return toast('Please log in to save projects','error');
  if (!currentSlides.length) return toast('Generate slides first','error');
  const btn = document.getElementById('saveBtn');
  btn.disabled=true; btn.innerHTML='<span class="spinner"></span> Saving...';
  try {
    const title = document.getElementById('inputText').value.trim().slice(0,60)||'Untitled';
    const res = await fetch(`${API}/projects/`,{
      method:'POST', headers:{'Content-Type':'application/json','Authorization':`Bearer ${token}`},
      body: JSON.stringify({title, slides:currentSlides})
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail||'Save failed');
    toast('Project saved!');
  } catch(e) { toast(e.message,'error'); }
  finally { btn.disabled=false; btn.innerHTML='☁ Save Project'; }
}

// ── PROJECTS ──────────────────────────────────────────
async function loadProjects() {
  const token = localStorage.getItem('token');
  const grid = document.getElementById('projectsGrid');
  if (!grid) return;
  if (!token) { grid.innerHTML='<p style="color:var(--text2)">Please <a href="login.html" style="color:var(--accent2)">log in</a> to see your projects.</p>'; return; }
  grid.innerHTML='<p style="color:var(--text2)">Loading...</p>';
  try {
    const res = await fetch(`${API}/projects/`,{headers:{'Authorization':`Bearer ${token}`}});
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail||'Failed');
    if (!data.length) { grid.innerHTML=`<div style="grid-column:1/-1;text-align:center;padding:3rem;color:var(--text2)"><div style="font-size:2.5rem;margin-bottom:1rem">📂</div><p>No saved projects yet.</p></div>`; return; }
    grid.innerHTML=data.map(p=>{
      const slides=typeof p.slides==='string'?JSON.parse(p.slides):p.slides;
      const date=p.created_at?new Date(p.created_at).toLocaleDateString():'';
      return `<div class="project-card" onclick="loadProject(${JSON.stringify(slides).replace(/"/g,'&quot;')})">
        <h3>${p.title}</h3>
        <div class="project-meta"><span>🎞 ${slides.length} slides</span>${date?`<span>· ${date}</span>`:''}</div>
        <div class="project-actions"><button class="btn btn-outline" style="font-size:0.8rem;padding:0.4rem 0.9rem" onclick="event.stopPropagation();deleteProject(${p.id},this)">Delete</button></div>
      </div>`;
    }).join('');
  } catch(e) { grid.innerHTML=`<p style="color:var(--error)">${e.message}</p>`; }
}

function loadProject(slides) {
  currentSlides=slides;
  renderSlides(slides);
  updateSlideCount();
  document.getElementById('actionsCard').style.display='';
  document.getElementById('dragHint').style.display='';
  showPage('app');
  toast('Project loaded!');
}

async function deleteProject(id, btn) {
  const token=localStorage.getItem('token');
  if (!token) return;
  btn.textContent='...';
  try {
    const res=await fetch(`${API}/projects/${id}`,{method:'DELETE',headers:{'Authorization':`Bearer ${token}`}});
    if (!res.ok) throw new Error('Delete failed');
    toast('Project deleted'); loadProjects();
  } catch(e) { toast(e.message,'error'); btn.textContent='Delete'; }
}

document.addEventListener('keydown', e => {
  if ((e.metaKey||e.ctrlKey)&&e.key==='Enter') generatePreview();
  if (e.key==='Escape') closeEditModal();
});

// ── GENERATE WITH WIZARD SETTINGS ────────────────────
async function generatePreviewWithSettings(ws) {
  const text = ws.topic;
  if (!text) return;

  const btn = document.getElementById('previewBtn');
  if (btn) { btn.disabled = true; btn.innerHTML = '<span class="spinner"></span> Generating...'; }
  document.getElementById('loadingBar').style.display = 'block';
  document.getElementById('slidesContainer').innerHTML = '';

  const interval = startProgress();

  try {
    const res = await fetch(`${API}/presentation/preview`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        text: ws.topic,
        slide_count: ws.count || 8,
        language: ws.language || 'English',
        density: ws.density || 'balanced',
        tone: ws.tone || 'professional'
      })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Generation failed');
    currentSlides = data;
    renderSlides(data);
    updateSlideCount();
    document.getElementById('actionsCard').style.display = '';
    document.getElementById('dragHint').style.display = '';
    saveToHistory(text, data);
    toast(`${data.length} slides generated!`);
  } catch(e) {
    toast(e.message, 'error');
    document.getElementById('slidesContainer').innerHTML = `
      <div class="empty-state"><div class="empty-icon">⚠️</div><h3>Generation failed</h3><p>${e.message}</p></div>`;
  } finally {
    stopProgress(interval);
    if (btn) { btn.disabled = false; btn.innerHTML = 'Generate Slides'; }
    document.getElementById('loadingBar').style.display = 'none';
  }
}