// 健康养生顾问 App - 完整前端应用（含电商/用户中心/管理后台）
const API = '';
let currentPage = 'today';
let healthTipsTab = 'diseases';
let knowSelfTab = 'symptom';
let currentData = {};
let currentUser = null;
let authToken = localStorage.getItem('ha_token') || null;
let cartCount = 0;
let unreadCount = 0;
let adminTab = 'dashboard';
let userTab = 'profile';

// ==================== API工具 ====================
async function api(path, opts = {}) {
    const headers = { 'Content-Type': 'application/json', ...(opts.headers || {}) };
    if (authToken) headers['Authorization'] = `Bearer ${authToken}`;
    const res = await fetch(API + path, { ...opts, headers });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
    return data;
}
function apiGet(path, params = {}) {
    const qs = new URLSearchParams(params).toString();
    return api(path + (qs ? '?' + qs : ''));
}
function apiPost(path, body = {}) { return api(path, { method: 'POST', body: JSON.stringify(body) }); }
function apiPut(path, body = {}) { return api(path, { method: 'PUT', body: JSON.stringify(body) }); }
function apiDel(path) { return api(path, { method: 'DELETE' }); }
function escHtml(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}
// 老年病关联标签（点击进入优选食材对应分类）
function geriatricChips(diseases, prefix) {
    const list = diseases || [];
    if (!list.length) return '';
    return `<div class="card-tags">${list.map(d=>`<span class="card-tag health-tag" onclick="event.stopPropagation();navigate('shop',{${prefix||'d'}:${JSON.stringify(d)}})" style="cursor:pointer" title="在优选食材中查看该分类">${escHtml(d)}</span>`).join('')}</div>`;
}
// 优质蛋白标签（v2.7：老年人饮食重点）
function proteinBadge(rec) {
    if (!rec || !rec.has_protein) return '';
    const src = rec.protein_source ? `<span class="protein-src">${escHtml(rec.protein_source)}</span>` : '';
    return `<span class="protein-badge" title="优质蛋白来源：${escHtml(rec.protein_source||'')}">🥚 优质蛋白${src}</span>`;
}
// 优质蛋白详情区（食谱详情页）
function proteinSection(item) {
    if (!item || !item.has_protein) return '';
    const src = item.protein_source || '';
    return `<div class="detail-section"><div class="detail-section-title">🥚 优质蛋白来源</div>
        <p class="detail-text">${src?`本品主要蛋白来源为 <b>${escHtml(src)}</b>，`:'本品'}富含优质蛋白，适合需要补充蛋白质的老年人及体弱者；建议清淡烹调（清蒸、炖、煮），每日每餐保证一份鱼/肉/蛋/豆制品。</p></div>`;
}
// 老年病关联详情区（含调理建议）
function geriatricSection(item) {
    const list = item.geriatric || [];
    if (!list.length) return '';
    const rows = list.map(m=>`
        <div class="geriatric-row">
            <span class="geriatric-disease" onclick="navigate('shop',{d:'${escHtml(m.disease)}'})" style="cursor:pointer">🩺 ${escHtml(m.disease)}</span>
            <span class="geriatric-reasons">${(m.reasons||[]).map(r=>`<span class="mini-tag">${escHtml(r)}</span>`).join('')}</span>
            <div class="geriatric-advice">💡 ${escHtml(m.advice)}</div>
        </div>`).join('');
    return `<div class="detail-section"><div class="detail-section-title">🩺 对常见老年病的辅助调理价值</div><div style="font-size:13px;color:var(--text-light);margin-bottom:10px">食疗/茶饮为日常辅助调理，不能替代正规医疗；确诊者请遵医嘱。</div>${rows}</div>`;
}

// ==================== 认证 ====================
async function checkAuth() {
    if (!authToken) { currentUser = null; return false; }
    try {
        const data = await apiGet('/api/auth/me');
        currentUser = data.user;
        return true;
    } catch { currentUser = null; authToken = null; localStorage.removeItem('ha_token'); return false; }
}
function requireLogin() {
    if (!currentUser) { showLoginModal(); return false; }
    return true;
}
function logout() {
    currentUser = null; authToken = null; localStorage.removeItem('ha_token');
    updateHeader(); showToast('已退出登录'); navigate('today');
}

// ==================== 微信登录模态框 ====================
let loginTicket = null;
let loginPollTimer = null;
function getInviteCodeFromUrl() {
    const params = new URLSearchParams(window.location.search);
    return params.get('invite') || params.get('invite_code') || '';
}
function showLoginModal(inviteCode) {
    const overlay = document.createElement('div');
    overlay.className = 'modal-overlay';
    overlay.id = 'login-modal';
    overlay.innerHTML = `
        <div class="modal">
            <button class="modal-close" onclick="closeLoginModal()">×</button>
            <div class="modal-title">微信一键登录</div>
            <div id="login-qrcode-area"><div class="loading"><div class="loading-spinner"></div>生成二维码中...</div></div>
            <button class="wechat-login-btn" onclick="simulateScan()">📱 模拟微信扫码登录</button>
            <p class="login-hint">使用微信扫描二维码登录<br>本机环境下点击上方按钮模拟扫码</p>
        </div>`;
    document.body.appendChild(overlay);
    initLoginQrcode(inviteCode);
}
function closeLoginModal() {
    const m = document.getElementById('login-modal');
    if (m) m.remove();
    if (loginPollTimer) { clearInterval(loginPollTimer); loginPollTimer = null; }
}
async function initLoginQrcode(inviteCode) {
    try {
        const data = await apiGet('/api/auth/qrcode', inviteCode ? { invite: inviteCode } : {});
        loginTicket = data.ticket;
        document.getElementById('login-qrcode-area').innerHTML = `<img src="${data.qrcode}" class="qrcode-display" alt="登录二维码">`;
        loginPollTimer = setInterval(pollLoginStatus, 2000);
    } catch (e) { document.getElementById('login-qrcode-area').innerHTML = `<p style="color:#e74c3c;text-align:center">${e.message}</p>`; }
}
async function pollLoginStatus() {
    if (!loginTicket) return;
    try {
        const data = await apiGet(`/api/auth/status/${loginTicket}`);
        if (data.status === 'confirmed') {
            clearInterval(loginPollTimer);
            closeLoginModal();
            showToast('登录成功');
            await checkAuth();
            updateHeader();
            if (currentPage === 'cart' || currentPage === 'user') renderPage();
        }
    } catch {}
}
async function simulateScan() {
    if (!loginTicket) return;
    try {
        const data = await apiPost(`/api/auth/scan/${loginTicket}`);
        authToken = data.token;
        localStorage.setItem('ha_token', authToken);
        clearInterval(loginPollTimer);
        closeLoginModal();
        await checkAuth();
        updateHeader();
        showToast('登录成功，欢迎 ' + (currentUser?.nickname || ''));
        if (currentPage === 'cart' || currentPage === 'user') renderPage();
        // 登录后检查Profile是否完成
        if (currentUser && !currentUser.profile_completed) {
            setTimeout(showProfileCompletion, 800);
        }
    } catch (e) { showToast(e.message); }
}

// ==================== 头部更新 ====================
function updateHeader() {
    let rightHtml = `<div class="cart-badge" onclick="navigate('cart')">🛒${cartCount > 0 ? `<span class="cart-count">${cartCount}</span>` : ''}</div>`;
    if (currentUser) {
        rightHtml += `<div class="cart-badge" onclick="navigate('messages')" style="position:relative">🔔${unreadCount > 0 ? `<span class="cart-count" style="background:#e74c3c">${unreadCount}</span>` : ''}</div>`;
        const initial = (currentUser.nickname || 'U').charAt(0);
        rightHtml += `<div class="user-btn" onclick="navigate('user')"><div class="user-avatar">${initial}</div><span>${currentUser.nickname}</span></div>`;
        if (currentUser.is_admin) rightHtml += `<div class="user-btn" onclick="navigate('admin')" style="background:#2c3e2d;color:white">⚙️ 管理</div>`;
    } else {
        rightHtml += `<div class="user-btn" onclick="showLoginModal(getInviteCodeFromUrl())">👤 登录</div>`;
    }
    const existing = document.querySelector('.header-right');
    if (existing) existing.innerHTML = rightHtml;
}
async function refreshCartCount() {
    if (!currentUser) { cartCount = 0; updateHeader(); return; }
    try { const data = await apiGet('/api/cart'); cartCount = data.count; } catch { cartCount = 0; }
    updateHeader();
}
async function refreshUnreadCount() {
    if (!currentUser) { unreadCount = 0; updateHeader(); return; }
    try { const data = await apiGet('/api/messages/unread-count'); unreadCount = data.unread_count; } catch { unreadCount = 0; }
    updateHeader();
}

// ==================== 页面导航 ====================
function navigate(page, params = {}) {
    currentPage = page; currentData = params;
    document.querySelectorAll('.nav-item').forEach(el => el.classList.toggle('active', el.dataset.page === page));
    window.scrollTo(0, 0);
    renderPage();
}
function renderPage() {
    const main = document.getElementById('main-content');
    const pages = {
        today: renderToday, 'health-tips': renderHealthTips, 'know-self': renderKnowSelf,
        diseases: renderDiseases, 'disease-detail': renderDiseaseDetail,
        symptom: renderSymptomCheck, dietary: renderDietaryTherapy, 'dietary-detail': renderDietaryDetail,
        foods: renderFoods, 'food-detail': renderFoodDetail, constitution: renderConstitution,
        'constitution-result': renderConstitutionResult, seasonal: renderSeasonal, prevention: renderPrevention,
        search: renderSearchResults, shop: renderShop, 'product-detail': renderProductDetail,
        cart: renderCart, checkout: renderCheckout, orders: renderOrders, 'order-detail': renderOrderDetail,
        user: renderUserCenter, admin: renderAdmin,
        messages: renderMessages, 'solar-term': renderSolarTermDetail, 'tcm-theory': renderTcmTheory,
        'tea-list': renderTeaList,
    };
    (pages[currentPage] || renderToday)();
}

// ==================== 今日食谱 ====================
async function renderToday() {
    const main = document.getElementById('main-content');
    main.innerHTML = `
        <div class="hero">
            <div class="hero-title">🌿 健康养生顾问</div>
            <div class="hero-subtitle">汇集疾病预防、食疗药膳、体质调理、节气养生知识，做您的私人健康管理助手</div>
            <div class="hero-search"><div class="search-box"><span class="search-icon">🔍</span>
                <input type="text" class="search-input" id="today-search" placeholder="搜索疾病、症状、食物、食疗方案..." autocomplete="off">
                <div class="search-suggestions" id="today-suggestions"></div></div></div>
        </div>
        <div id="calendar-section"><div class="loading"><div class="loading-spinner"></div>正在加载今日时令...</div></div>
        <div id="daily-tip-section"></div>
        <div id="today-meals-section"><div class="loading"><div class="loading-spinner"></div>正在为您定制今日食谱...</div></div>`;
    setupSearch(document.getElementById('today-search'), document.getElementById('today-suggestions'));
    // 节气+阴历日历（主页顶部，让用户打开即知当前时令）
    try { await renderCalendarToday(); } catch(e) { document.getElementById('calendar-section').innerHTML = ''; }
    // 每日健康贴士
    try { const tip = await apiGet('/api/daily-tip'); document.getElementById('daily-tip-section').innerHTML = `<div class="daily-tip"><div class="daily-tip-label">💡 每日健康贴士</div><div class="daily-tip-title">${tip.title||''}</div><div class="daily-tip-content">${tip.content||''}</div></div>`; } catch {}
    // 今日食谱
    try {
        const data = await apiGet('/api/today/meals');
        const section = document.getElementById('today-meals-section');
        const profileInfo = data.used_profile
            ? `<span class="card-category">基于您的Profile：${data.season} · ${data.region||'未设置'} · ${data.constitution||'未测评'} · ${data.age||'?'}岁${data.gender==='male'?'·男':data.gender==='female'?'·女':''}</span>`
            : `<span class="card-category">${data.season}通用推荐（登录并完善Profile获取精准推荐）</span>`;
        // 三餐展示（茶饮由下方"今日养生茶"专区统一展示，避免重复）
        const mealKeys = ['breakfast', 'lunch', 'dinner'];
        let mealsHtml = '';
        for (const key of mealKeys) {
            const meal = data.meals[key];
            if (!meal) continue;
            const mainIng = (meal.main_ingredients||[]).filter(i=>i);
            const ingHtml = mainIng.length ? `<div style="font-size:12px;color:var(--primary);margin-top:6px;font-weight:600">主要食材：${mainIng.join('、')}</div>` : '';
            const allIng = (meal.ingredients||[]).join('、');
            const dishType = meal.dish_type ? `<span style="font-size:11px;background:var(--bg-secondary);padding:2px 8px;border-radius:10px;margin-left:6px">${meal.dish_type}</span>` : '';
            const pairing = meal.pairing ? `<div style="font-size:12px;color:#e67e22;margin-top:6px">🍽️ ${meal.pairing}</div>` : '';
            mealsHtml += `<div class="card" style="cursor:pointer" onclick="navigate('dietary-detail',{id:'${meal.id}'})">
                <span class="card-category">${meal.meal_name||key}${dishType}${proteinBadge(meal)}</span>
                <div class="card-title">${meal.name}</div>
                <div class="card-desc">${meal.efficacy||''}</div>
                <div style="font-size:12px;color:var(--text-light);margin-top:8px">食材：${allIng}</div>
                ${ingHtml}
                ${(meal.geriatric_diseases||[]).length?`<div style="margin-top:8px">${geriatricChips(meal.geriatric_diseases)}</div>`:''}
                ${pairing}
            </div>`;
        }
        // 今日优选食材（与食谱关联，可购买）
        let foodsHtml = '';
        const ingredients = data.today_ingredients || [];
        const purchasable = ingredients.filter(i => i.product_id);
        if (purchasable.length) {
            foodsHtml = `<h3 style="margin:24px 0 12px">🛒 今日优选食材（食谱用料，一键购买）</h3><div class="card-grid">${purchasable.map(i=>`<div class="card" style="cursor:pointer" onclick="navigate('product-detail',{id:${i.product_id}})">
                <span class="card-category">${i.category||'食材'}</span>
                <div class="card-title">${i.product_name}</div>
                <div class="card-desc">用于：${i.used_in||i.ingredient}${i.meal_name?'（'+i.meal_name+'）':''}</div>
                <div style="color:var(--primary);font-weight:700;margin-top:8px">¥${i.price}</div>
            </div>`).join('')}</div>`;
        }
        // 7天预览
        let weekHtml = `<div id="week-preview" style="margin-top:24px"><div style="display:flex;justify-content:space-between;align-items:center;cursor:pointer" onclick="toggleWeekPreview()"><h3 style="margin:0">📅 本周食谱预览</h3><span id="week-toggle-icon" style="font-size:20px">▼</span></div><div id="week-content" style="display:none;margin-top:12px"><div class="loading"><div class="loading-spinner"></div>加载中...</div></div></div>`;
        section.innerHTML = `<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;flex-wrap:wrap;gap:8px"><h2 class="page-title" style="margin:0">🍽️ 今日食谱 · ${data.weekday||''}</h2>${profileInfo}</div>
            <div class="card-grid">${mealsHtml}</div>
            ${data.protein_tip?`<div class="protein-tip">🥚 ${escHtml(data.protein_tip)}</div>`:''}
            <div id="today-tea-section" style="margin-top:20px"><div class="loading"><div class="loading-spinner"></div>为您精选今日养生茶...</div></div>
            ${foodsHtml}${weekHtml}`;
        // 异步加载今日养生茶（每天一款，含完整做法）
        loadTodayTea();
        // 异步加载7天预览
        loadWeekPreview();
    } catch(e) { document.getElementById('today-meals-section').innerHTML = `<div class="empty-state">食谱加载失败：${e.message}</div>`; }
}

function toggleWeekPreview() {
    const c = document.getElementById('week-content');
    const icon = document.getElementById('week-toggle-icon');
    if (!c) return;
    if (c.style.display === 'none') { c.style.display = 'block'; icon.textContent = '▲'; }
    else { c.style.display = 'none'; icon.textContent = '▼'; }
}

// ==================== 今日养生茶（每天一款） ====================
async function loadTodayTea() {
    const section = document.getElementById('today-tea-section');
    if (!section) return;
    try {
        const data = await apiGet('/api/tea/daily');
        const tea = data.tea;
        if (!tea) { section.innerHTML = ''; return; }
        const base = data.region || '';
        const cond = data.constitution || '';
        section.innerHTML = `<div class="card" style="background:linear-gradient(135deg,#f5f7fa 0%,#eef5ee 100%);border:1px solid var(--primary);position:relative">
            <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:8px">
                <div><span class="card-category">🍵 今日养生茶 · ${data.season||''}${base?' · '+base:''}${cond?' · '+cond:''}</span>
                <div class="card-title" style="font-size:20px">${tea.name}</div></div>
                <div style="font-size:12px;color:var(--primary);font-weight:600">每日一款 · 周内不重样</div>
            </div>
            <div class="card-desc">${tea.efficacy||''}</div>
            <div style="font-size:13px;color:var(--text);margin-top:10px"><b>食材：</b>${(tea.ingredients||[]).join('、')}</div>
            <div style="font-size:13px;color:var(--text);margin-top:6px"><b>制作方法：</b>${tea.method||''}</div>
            ${(tea.taboo&&tea.taboo[0]&&tea.taboo[0]!=='无')?`<div style="font-size:12px;color:#e67e22;margin-top:6px"><b>注意：</b>${tea.taboo.join('；')}</div>`:''}
            ${(tea.geriatric_diseases||[]).length?`<div style="margin-top:8px">${geriatricChips(tea.geriatric_diseases)}</div>`:''}
            <div style="margin-top:10px"><button class="btn btn-outline" style="padding:6px 14px;font-size:13px" onclick="navigate('tea-list')">☕ 查看更多养生茶</button></div>
        </div>`;
    } catch(e) { section.innerHTML = ''; }
}

// ==================== 养生茶饮浏览页 ====================
async function renderTeaList(container) {
    const main = container || document.getElementById('main-content');
    const regions = ['','华北','东北','华东','华中','华南','西南','西北','港澳台'];
    const seasons = ['','春季','夏季','秋季','冬季'];
    let region = currentData.region || '';
    let season = currentData.season || '';
    let symptom = currentData.symptom || '';
    const symptomInput = `<input type="text" id="tea-symptom" class="search-input" placeholder="输入症状（如：失眠、湿热、气虚）" value="${symptom}" style="max-width:260px">`;
    main.innerHTML = `${container?'':'<button class="btn btn-back" onclick="navigate(\'today\')">← 返回</button>'}
        <h1 class="page-title">🍵 养生健康茶饮</h1>
        <p class="page-subtitle">药食同源 · 按地区/时令/体质/病症精选 · 每日一款不重样</p>
        <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:16px 0">
            <select id="tea-region" class="search-input" style="max-width:150px">${regions.map(r=>`<option value="${r}" ${r===region?'selected':''}>${r||'全部地区'}</option>`).join('')}</select>
            <select id="tea-season" class="search-input" style="max-width:130px">${seasons.map(s=>`<option value="${s}" ${s===season?'selected':''}>${s||'全部时令'}</option>`).join('')}</select>
            ${symptomInput}
            <button class="btn btn-primary" onclick="searchTeas()">筛选</button>
        </div>
        <div id="tea-list-content"><div class="loading"><div class="loading-spinner"></div>加载养生茶...</div></div>`;
    await searchTeas();
}

async function searchTeas() {
    const content = document.getElementById('tea-list-content');
    if (!content) return;
    const region = document.getElementById('tea-region') ? document.getElementById('tea-region').value : (currentData.region||'');
    const season = document.getElementById('tea-season') ? document.getElementById('tea-season').value : (currentData.season||'');
    const symptom = document.getElementById('tea-symptom') ? document.getElementById('tea-symptom').value.trim() : (currentData.symptom||'');
    try {
        const params = new URLSearchParams({limit:'30'});
        if (region) params.set('region', region);
        if (season) params.set('season', season);
        if (symptom) params.set('symptom', symptom);
        const data = await apiGet('/api/tea/list?'+params.toString());
        const teas = data.teas || [];
        if (!teas.length) { content.innerHTML = `<div class="empty-state">未找到符合条件的养生茶，试试放宽筛选条件</div>`; return; }
        content.innerHTML = `<div style="font-size:13px;color:var(--text-light);margin-bottom:10px">共 ${data.total} 款养生茶（已按地区×时令去重，展示前 ${teas.length} 款）</div><div class="card-grid">${teas.map(t=>`<div class="card" style="cursor:pointer">
            <span class="card-category">${t.region||''} · ${t.season||''}${t.nature?' · '+t.nature+'性':''}</span>
            <div class="card-title">${t.name}</div>
            <div class="card-desc" style="display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden">${t.efficacy||''}</div>
            <div style="font-size:12px;color:var(--text-light);margin-top:6px">对症：${(t.suitable_for||[]).slice(0,4).join('、')}</div>
            ${(t.geriatric_diseases||[]).length?`<div style="margin-top:6px">${geriatricChips(t.geriatric_diseases)}</div>`:''}
        </div>`).join('')}</div>`;
        // 绑定详情弹窗
        document.querySelectorAll('#tea-list-content .card').forEach((card, i) => {
            card.addEventListener('click', () => showTeaDetail(teas[i]));
        });
    } catch(e) { content.innerHTML = `<div class="empty-state">加载失败：${e.message}</div>`; }
}

function showTeaDetail(tea) {
    const taboo = (tea.taboo||[]).filter(x=>x && x!=='无').join('；');
    const geri = (tea.geriatric_diseases||[]).filter(Boolean);
    showModal(`<span class="card-category">${tea.region||''} · ${tea.season||''}${tea.nature?' · '+tea.nature+'性':''}</span>
        <div style="font-size:22px;font-weight:700;margin:6px 0">🍵 ${tea.name}</div>
        <div class="card-desc">${tea.efficacy||''}</div>
        <div style="margin-top:12px;font-size:14px"><b>食材：</b>${(tea.ingredients||[]).join('、')}</div>
        <div style="margin-top:8px;font-size:14px;line-height:1.7"><b>制作方法：</b>${tea.method||''}</div>
        <div style="margin-top:8px;font-size:13px;color:var(--text-light)"><b>适用：</b>${(tea.suitable_for||[]).join('、')}</div>
        ${taboo?`<div style="margin-top:8px;font-size:13px;color:#e67e22"><b>注意：</b>${taboo}</div>`:''}
        ${geri.length?`<div style="margin-top:12px"><div style="font-size:13px;font-weight:600;margin-bottom:6px">🩺 对常见老年病的辅助调理价值</div>${geriatricChips(geri)}</div>`:''}
        ${geri.length?`<div style="margin-top:8px;font-size:12px;color:var(--text-light)">食疗茶饮为日常辅助调理，不能替代正规医疗；确诊者请遵医嘱。</div>`:''}`);
}

// ==================== 节气+阴历日历组件 ====================
async function renderCalendarToday() {
    const data = await apiGet('/api/calendar/today');
    const section = document.getElementById('calendar-section');
    if (!section) return;
    const term = data.solar_term || {};
    const lunar = data.lunar || {};
    const moon = data.moon_phase || {};
    const mh = data.month_health || {};
    const weekMap = {'Monday':'周一','Tuesday':'周二','Wednesday':'周三','Thursday':'周四','Friday':'周五','Saturday':'周六','Sunday':'周日'};
    const weekCn = weekMap[data.weekday] || data.weekday;

    // 三候名称展示
    const sanhouHtml = term.sanhou_name
        ? `<div style="font-size:12px;color:var(--text-light);margin-top:4px">三候·${term.sanhou_period}：<b style="color:var(--secondary)">${term.sanhou_name}</b> ${term.sanhou_desc||''}</div>`
        : '';

    section.innerHTML = `
    <div class="calendar-card" style="background:linear-gradient(135deg,#2d8659 0%,#1e6b45 100%);border-radius:14px;color:#fff;padding:18px 20px;margin-bottom:16px">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px">
            <div>
                <div style="font-size:14px;opacity:.9">📅 ${data.date} ${weekCn} · ${data.season}</div>
                <div style="font-size:22px;font-weight:700;margin-top:4px">${term.name} · 农历${lunar.month_name}${lunar.day_name}</div>
                <div style="font-size:12px;opacity:.85;margin-top:2px">${lunar.year_name}年 · ${lunar.monthly_sign||''} · 月相：${moon.name}</div>
            </div>
            <div style="text-align:right;font-size:12px;opacity:.9">
                <div>🌿 ${term.sanhou_period||''}（第${term.sanhou_index||''}候）</div>
                <div>下一个节气：${term.next_term?term.next_term.name:''} ${term.next_term?term.next_term.date.slice(5):''}</div>
            </div>
        </div>
        ${sanhouHtml}
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px;margin-top:12px">
            <div class="cal-cell" style="background:rgba(255,255,255,.14);border-radius:10px;padding:10px 12px">
                <div style="font-size:12px;font-weight:600;margin-bottom:4px">🍃 自然界变化</div>
                <div style="font-size:13px;line-height:1.5">${term.nature_change||''}</div>
            </div>
            <div class="cal-cell" style="background:rgba(255,255,255,.14);border-radius:10px;padding:10px 12px">
                <div style="font-size:12px;font-weight:600;margin-bottom:4px">🧍 身体感受</div>
                <div style="font-size:13px;line-height:1.5">${term.body_feel||''}</div>
            </div>
            <div class="cal-cell" style="background:rgba(255,255,255,.14);border-radius:10px;padding:10px 12px">
                <div style="font-size:12px;font-weight:600;margin-bottom:4px">🥗 饮食调整</div>
                <div style="font-size:13px;line-height:1.5">${term.dietary_advice||''}</div>
            </div>
            <div class="cal-cell" style="background:rgba(255,255,255,.14);border-radius:10px;padding:10px 12px">
                <div style="font-size:12px;font-weight:600;margin-bottom:4px">🌙 本月养生（农历${lunar.month_name||''}）</div>
                <div style="font-size:13px;line-height:1.5">${mh.body_effect||''} ${mh.dietary_advice||''}</div>
            </div>
        </div>
        <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:10px">
            <div style="background:rgba(255,255,255,.14);border-radius:10px;padding:8px 12px;font-size:12px;flex:1;min-width:200px">🌕 ${moon.name}：${moon.effect||''} ${moon.advice||''}</div>
            <div style="background:rgba(255,255,255,.14);border-radius:10px;padding:8px 12px;font-size:12px;flex:1;min-width:200px">🏡 起居调养：${term.life_advice||''}${term.taboo?' ⚠️ '+term.taboo:''}</div>
        </div>
        <div style="margin-top:10px;text-align:right">
            <span style="font-size:12px;cursor:pointer;opacity:.9;text-decoration:underline" onclick="navigate('solar-term',{})">查看24节气详解 →</span>
        </div>
    </div>`;
}

async function loadWeekPreview() {
    try {
        const data = await apiGet('/api/today/week');
        const c = document.getElementById('week-content');
        if (!c) return;
        const rows = (data.week||[]).map(d=>`<tr>
            <td style="padding:8px 12px;font-weight:600;white-space:nowrap">${d.date.slice(5)} ${d.weekday}</td>
            <td style="padding:8px 12px">${d.breakfast||'-'}</td>
            <td style="padding:8px 12px">${d.lunch||'-'}</td>
            <td style="padding:8px 12px">${d.dinner||'-'}</td>
            <td style="padding:8px 12px;color:var(--text-light)">${d.tea||'-'}</td>
        </tr>`).join('');
        c.innerHTML = `<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;font-size:13px">
            <thead><tr style="background:var(--bg-secondary)">
                <th style="padding:8px 12px;text-align:left">日期</th>
                <th style="padding:8px 12px;text-align:left">早餐</th>
                <th style="padding:8px 12px;text-align:left">午餐</th>
                <th style="padding:8px 12px;text-align:left">晚餐</th>
                <th style="padding:8px 12px;text-align:left">茶饮</th>
            </tr></thead><tbody>${rows}</tbody></table></div>`;
    } catch(e) {
        const c = document.getElementById('week-content');
        if (c) c.innerHTML = `<div style="color:var(--text-light);font-size:13px">周预览加载失败</div>`;
    }
}

// ==================== 健康小贴士（二级菜单） ====================
function renderHealthTips() {
    const main = document.getElementById('main-content');
    const tabs = [
        {key:'diseases', label:'📚 疾病百科'},
        {key:'dietary', label:'🍲 食疗药膳'},
        {key:'regional', label:'🗺️ 地区食谱'},
        {key:'foods', label:'🥗 食物百科'},
        {key:'seasonal', label:'🌸 节气养生'},
        {key:'tea', label:'🍵 养生茶饮'},
    ];
    main.innerHTML = `<h1 class="page-title">健康小贴士</h1>
        <div class="sub-nav">${tabs.map(t=>`<div class="sub-nav-item ${healthTipsTab===t.key?'active':''}" onclick="switchHealthTips('${t.key}')">${t.label}</div>`).join('')}</div>
        <div id="health-tips-content"></div>`;
    renderHealthTipsContent();
}
function switchHealthTips(tab) { healthTipsTab = tab; renderHealthTips(); }
function renderHealthTipsContent() {
    const c = document.getElementById('health-tips-content');
    if (!c) return;
    if (healthTipsTab === 'diseases') renderDiseases(c);
    else if (healthTipsTab === 'dietary') renderDietaryTherapy(c);
    else if (healthTipsTab === 'regional') renderRegionalRecipes(c);
    else if (healthTipsTab === 'foods') renderFoods(c);
    else if (healthTipsTab === 'seasonal') renderSeasonal(c);
    else if (healthTipsTab === 'tea') renderTeaList(c);
}

// ==================== 认识自己（二级菜单） ====================
function renderKnowSelf() {
    const main = document.getElementById('main-content');
    const tabs = [
        {key:'symptom', label:'🩺 症状自查'},
        {key:'constitution', label:'🧬 体质辨识'},
    ];
    main.innerHTML = `<h1 class="page-title">认识自己</h1>
        <div class="sub-nav">${tabs.map(t=>`<div class="sub-nav-item ${knowSelfTab===t.key?'active':''}" onclick="switchKnowSelf('${t.key}')">${t.label}</div>`).join('')}</div>
        <div id="know-self-content"></div>`;
    renderKnowSelfContent();
}
function switchKnowSelf(tab) { knowSelfTab = tab; renderKnowSelf(); }
function renderKnowSelfContent() {
    const c = document.getElementById('know-self-content');
    if (!c) return;
    if (knowSelfTab === 'symptom') renderSymptomCheck(c);
    else if (knowSelfTab === 'constitution') renderConstitution(c);
}

// ==================== 搜索 ====================
function setupSearch(input, suggestions) {
    let t;
    input.addEventListener('input', () => {
        clearTimeout(t); const q = input.value.trim();
        if (!q) { suggestions.classList.remove('show'); return; }
        t = setTimeout(async () => {
            try {
                const data = await apiGet('/api/suggest', { q, limit: 8 });
                if (data.suggestions.length) {
                    const cn = { diseases:'疾病', subhealth:'亚健康', dietary_therapy:'食疗', foods:'食物', constitutions:'体质', seasonal:'节气', prevention:'保健' };
                    suggestions.innerHTML = data.suggestions.map(s => `<div class="suggestion-item" onclick="selectSuggestion('${s.name}','${s.category}','${s.id}')"><span>${s.name}</span><span class="suggestion-cat">${cn[s.category]||s.category}</span></div>`).join('');
                    suggestions.classList.add('show');
                } else suggestions.classList.remove('show');
            } catch {}
        }, 200);
    });
    input.addEventListener('keydown', e => { if (e.key==='Enter') { suggestions.classList.remove('show'); navigate('search',{q:input.value.trim()}); } });
    document.addEventListener('click', e => { if (!suggestions.contains(e.target) && e.target!==input) suggestions.classList.remove('show'); });
}
function selectSuggestion(name, category, id) {
    document.querySelectorAll('.search-suggestions').forEach(s => s.classList.remove('show'));
    if (category==='diseases'||category==='subhealth') navigate('disease-detail',{id});
    else if (category==='dietary_therapy') navigate('dietary-detail',{id});
    else if (category==='foods') navigate('food-detail',{name});
    else navigate('search',{q:name});
}
async function renderSearchResults() {
    const main = document.getElementById('main-content'); const q = currentData.q||'';
    main.innerHTML = `<button class="btn btn-back" onclick="navigate('today')">← 返回首页</button><h1 class="page-title">搜索结果</h1><p class="page-subtitle">关键词："${q}"</p>
        <div class="search-box"><span class="search-icon">🔍</span><input type="text" class="search-input" id="search-input" value="${q}" autocomplete="off"><div class="search-suggestions" id="search-suggestions"></div></div>
        <div id="search-results"><div class="loading"><div class="loading-spinner"></div>搜索中...</div></div>`;
    setupSearch(document.getElementById('search-input'), document.getElementById('search-suggestions'));
    try {
        const data = await apiGet('/api/search',{q,limit:50});
        const c = document.getElementById('search-results');
        if (!data.count) { c.innerHTML = `<div class="empty-state"><div class="empty-icon">🔍</div><p>未找到与"${q}"相关的内容</p></div>`; return; }
        c.innerHTML = `<p style="margin-bottom:16px;color:var(--text-light)">共找到 ${data.count} 条结果</p>` + renderCardGrid(data.results,true);
    } catch(e) { document.getElementById('search-results').innerHTML = `<div class="empty-state">搜索失败：${e.message}</div>`; }
}
function renderCardGrid(items, showScore) {
    const cn = { diseases:'疾病', subhealth:'亚健康', dietary_therapy:'食疗', foods:'食物', constitutions:'体质', seasonal:'节气', prevention:'保健' };
    return `<div class="card-grid">${items.map(item => {
        const cat = item._category||''; const title = item.name||item.title||item.season||'未知';
        const desc = item.character||item.efficacy||item.content||(item.symptoms||[]).join('、')||'';
        const tags = (item.symptoms||[]).slice(0,3).concat((item.suitable_for||[]).slice(0,3));
        const score = showScore&&item._score?`<span style="color:var(--primary);font-size:12px">相关度 ${item._score}</span>`:'';
        const geri = (item.geriatric_diseases||[]).filter(Boolean);
        return `<div class="card" onclick="handleCardClick('${cat}','${item.id||title}')"><span class="card-category">${cn[cat]||cat} ${score}</span><div class="card-title">${title}</div><div class="card-desc">${desc}</div>${tags.length?`<div class="card-tags">${tags.map(t=>`<span class="card-tag">${t}</span>`).join('')}</div>`:''}${geri.length?`<div style="margin-top:6px">${geriatricChips(geri)}</div>`:''}</div>`;
    }).join('')}</div>`;
}
function handleCardClick(category, id) {
    if (category==='diseases'||category==='subhealth') navigate('disease-detail',{id});
    else if (category==='dietary_therapy') navigate('dietary-detail',{id});
    else if (category==='foods') navigate('food-detail',{name:id});
    else navigate('search',{q:id});
}

// ==================== 疾病/食疗/食物/体质/节气/预防（原有页面，增加购物车图标） ====================
async function renderDiseases(container) {
    const main = container || document.getElementById('main-content');
    main.innerHTML = `<h1 class="page-title">疾病百科</h1><p class="page-subtitle">常见疾病与亚健康状态的预防保护恢复全指南</p>
        <div class="search-box"><span class="search-icon">🔍</span><input type="text" class="search-input" id="disease-search" placeholder="搜索疾病名称或症状..." autocomplete="off"><div class="search-suggestions" id="disease-suggestions"></div></div>
        <div class="filter-bar" id="disease-filters"></div><div id="disease-list"><div class="loading"><div class="loading-spinner"></div>加载中...</div></div>`;
    setupSearch(document.getElementById('disease-search'), document.getElementById('disease-suggestions'));
    try {
        const [d, s] = await Promise.all([apiGet('/api/diseases'), apiGet('/api/subhealth')]);
        const all = [...d.diseases.map(x=>({...x,_category:'diseases'})), ...s.subhealth.map(x=>({...x,_category:'subhealth'}))];
        const cats = [...new Set(all.map(x=>x.category))];
        document.getElementById('disease-filters').innerHTML = `<button class="filter-btn active" onclick="filterDiseases('all')">全部 (${all.length})</button>` + cats.map(c=>`<button class="filter-btn" onclick="filterDiseases('${c}')">${c} (${all.filter(x=>x.category===c).length})</button>`).join('');
        window._allDiseases = all;
        document.getElementById('disease-list').innerHTML = renderCardGrid(all);
    } catch(e) { document.getElementById('disease-list').innerHTML = `<div class="empty-state">加载失败：${e.message}</div>`; }
}
function filterDiseases(cat) {
    document.querySelectorAll('#disease-filters .filter-btn').forEach(b=>b.classList.remove('active'));
    event.target.classList.add('active');
    document.getElementById('disease-list').innerHTML = renderCardGrid(cat==='all'?window._allDiseases:window._allDiseases.filter(x=>x.category===cat));
}

async function renderDiseaseDetail() {
    const main = document.getElementById('main-content'); const id = currentData.id;
    main.innerHTML = `<div class="loading"><div class="loading-spinner"></div>加载中...</div>`;
    try {
        const d = await apiGet(`/api/diseases/${id}`); const info = d.basic_info;
        let html = `<button class="btn btn-back" onclick="navigate('diseases')">← 返回列表</button><div class="detail-container"><div class="detail-header"><h1 class="detail-title">${info.name}</h1><div class="detail-meta"><span class="card-category">${info.category}</span><span class="cart-icon-inline" onclick="event.stopPropagation();navigate('shop')">🛒 购买相关食材</span></div></div>`;
        if (info.symptoms?.length) html += `<div class="detail-section"><div class="detail-section-title">常见症状</div><div class="food-badges">${info.symptoms.map(s=>`<span class="food-badge food-good">${s}</span>`).join('')}</div></div>`;
        if (info.causes?.length) html += `<div class="detail-section"><div class="detail-section-title">常见病因</div><ul class="detail-list">${info.causes.map(c=>`<li>${c}</li>`).join('')}</ul></div>`;
        if (d.prevention?.length) html += `<div class="detail-section"><div class="detail-section-title">🛡️ 预防措施</div><ul class="detail-list">${d.prevention.map(p=>`<li>${p}</li>`).join('')}</ul></div>`;
        if (d.protection?.length) html += `<div class="detail-section"><div class="detail-section-title">⚠️ 日常保护</div><ul class="detail-list">${d.protection.map(p=>`<li>${p}</li>`).join('')}</ul></div>`;
        if (d.recovery?.length) html += `<div class="detail-section"><div class="detail-section-title">💪 恢复调理</div><ul class="detail-list">${d.recovery.map(r=>`<li>${r}</li>`).join('')}</ul></div>`;
        if (d.dietary_therapy?.length) html += `<div class="detail-section"><div class="detail-section-title">🍲 食疗方案（含具体做法）</div><ul class="detail-list">${d.dietary_therapy.map(x=>`<li>${x}</li>`).join('')}</ul></div>`;
        if (d.recommended_foods?.length) html += `<div class="detail-section"><div class="detail-section-title">✅ 推荐食材（点击购买）</div><div class="food-badges">${d.recommended_foods.map(f=>`<span class="food-badge food-good" style="cursor:pointer" onclick="navigate('shop',{q:'${f}'})">${f} 🛒</span>`).join('')}</div></div>`;
        if (d.forbidden_foods?.length) html += `<div class="detail-section"><div class="detail-section-title">❌ 禁忌食物</div><div class="food-badges">${d.forbidden_foods.map(f=>`<span class="food-badge food-bad">${f}</span>`).join('')}</div></div>`;
        if (d.lifestyle) html += `<div class="detail-section"><div class="detail-section-title">🏃 生活方式</div><p class="detail-text">${d.lifestyle}</p></div>`;
        if (d.exercise) html += `<div class="detail-section"><div class="detail-section-title">🏃‍♂️ 运动建议</div><p class="detail-text">${d.exercise}</p></div>`;
        if (d.when_to_see_doctor) html += `<div class="danger-box"><div class="danger-box-title">🚨 何时就医</div><p>${d.when_to_see_doctor}</p></div>`;
        if (d.related_recipes?.length) html += `<div class="detail-section"><div class="detail-section-title">🍲 相关食疗食谱（含做法）</div><div class="card-grid">${d.related_recipes.map(r=>`<div class="card" onclick="navigate('dietary-detail',{id:'${r.id}'})"><span class="card-category">${r.category}</span><div class="card-title">${r.name}</div><div class="card-desc">${r.efficacy}</div></div>`).join('')}</div></div>`;
        html += '</div>';
        main.innerHTML = html;
    } catch(e) { main.innerHTML = `<div class="empty-state">加载失败：${e.message}</div>`; }
}

async function renderSymptomCheck(container) {
    const main = container || document.getElementById('main-content');
    const common = ['头痛','头晕','咳嗽','发热','腹痛','腹泻','便秘','失眠','乏力','心悸','胸闷','恶心','关节痛','皮肤瘙痒','口干','食欲减退'];
    main.innerHTML = `<h1 class="page-title">症状自查</h1><p class="page-subtitle">选择或输入您的症状，获取相关健康建议（仅供参考，不能替代医疗诊断）</p>
        <div class="symptom-input-area"><div class="search-box"><span class="search-icon">🔍</span><input type="text" class="search-input" id="symptom-input" placeholder="输入症状后按回车添加..." autocomplete="off"></div>
        <div class="symptom-tags" id="selected-symptoms"></div>
        <div style="margin-top:16px"><span style="color:var(--text-light);font-size:14px">常见症状：</span><div class="common-symptoms">${common.map(s=>`<button class="common-symptom-btn" onclick="addSymptom('${s}')">+ ${s}</button>`).join('')}</div></div>
        <div style="margin-top:20px;display:flex;gap:12px"><button class="btn btn-primary" onclick="doSymptomCheck()">🔍 开始分析</button><button class="btn btn-outline" onclick="clearSymptoms()">清空</button></div></div>
        <div id="symptom-results"></div>`;
    window._selectedSymptoms = []; updateSymptomTags();
    document.getElementById('symptom-input').addEventListener('keydown', e => { if(e.key==='Enter'){const v=e.target.value.trim();if(v)addSymptom(v);e.target.value='';} });
}
function addSymptom(s) { if(!window._selectedSymptoms)window._selectedSymptoms=[]; if(!window._selectedSymptoms.includes(s)){window._selectedSymptoms.push(s);updateSymptomTags();} }
function removeSymptom(s) { window._selectedSymptoms=window._selectedSymptoms.filter(x=>x!==s); updateSymptomTags(); }
function clearSymptoms() { window._selectedSymptoms=[]; updateSymptomTags(); document.getElementById('symptom-results').innerHTML=''; }
function updateSymptomTags() { const c=document.getElementById('selected-symptoms'); if(!c)return; if(!window._selectedSymptoms?.length){c.innerHTML='<span style="color:var(--text-light);font-size:14px">尚未选择症状</span>';return;} c.innerHTML=window._selectedSymptoms.map(s=>`<span class="symptom-tag">${s} <span class="symptom-tag-remove" onclick="removeSymptom('${s}')">×</span></span>`).join(''); }
async function doSymptomCheck() {
    const symptoms = window._selectedSymptoms||[]; if(!symptoms.length){showToast('请先选择或输入症状');return;}
    const c=document.getElementById('symptom-results'); c.innerHTML=`<div class="loading"><div class="loading-spinner"></div>分析中...</div>`;
    try {
        const data = await apiPost('/api/symptom-check',{symptoms});
        let h = `<div class="warning-box"><div class="warning-box-title">⚠️ 重要提示</div><p>${data.disclaimer}</p></div>`;
        if(!data.matched_conditions.length) h += `<div class="empty-state"><div class="empty-icon">📋</div><p>未匹配到明确的健康问题</p><p>建议咨询专业医生获取准确诊断</p></div>`;
        else { h += `<h3 style="margin-bottom:16px">可能相关的健康问题 (${data.matched_conditions.length})</h3>` + renderCardGrid(data.matched_conditions,true); }
        h += `<div class="detail-section" style="margin-top:24px"><div class="detail-section-title">💡 通用建议</div><ul class="detail-list">${data.general_advice.map(a=>`<li>${a}</li>`).join('')}</ul></div>`;
        c.innerHTML = h;
    } catch(e) { c.innerHTML = `<div class="empty-state">分析失败：${e.message}</div>`; }
}

// ==================== 地区×时令食谱库 ====================
let regionalFilter = {region:'', season:'', symptom:'', type:''};
async function renderRegionalRecipes(container) {
    const main = container || document.getElementById('main-content');
    const [meta, health] = await Promise.all([apiGet('/api/recipes/regional/meta'), apiGet('/api/shop/health-categories').catch(()=>({diseases:[]}))]);
    const regions = meta.regions || [];
    const seasons = meta.seasons || [];
    const types = meta.dish_types || [];
    const symptoms = meta.symptoms || [];
    const diseases = health.diseases || [];
    const sel = (list, key, placeholder) => `<select class="regional-select" onchange="regionalFilter['${key}']=this.value;loadRegionalRecipes()">
        <option value="">${placeholder}</option>${list.map(x=>`<option value="${x}" ${regionalFilter[key]===x?'selected':''}>${x}</option>`).join('')}</select>`;
    main.innerHTML = `<h1 class="page-title">🗺️ 地区×时令食谱库</h1>
        <p class="page-subtitle">汇集全国各地、各时令特色养生餐（以当地特色农产品和药食同源食材为原料），共 ${meta.total} 道</p>
        <div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:16px">
            ${sel(regions,'region','🌍 全部地区')}${sel(seasons,'season','🌸 全部时令')}
            ${sel(types,'type','🍽️ 全部类型')}${sel(symptoms,'symptom','✨ 全部对症')}
            ${sel(diseases,'geriatric','🩺 老年病')}
            <button class="btn" onclick="regionalFilter={region:'',season:'',symptom:'',type:'',geriatric:''};renderRegionalRecipes()">重置</button>
        </div>
        <div id="regional-list"><div class="loading"><div class="loading-spinner"></div>加载中...</div></div>`;
    await loadRegionalRecipes();
}
async function loadRegionalRecipes() {
    const listEl = document.getElementById('regional-list');
    if (!listEl) return;
    listEl.innerHTML = `<div class="loading"><div class="loading-spinner"></div>加载中...</div>`;
    try {
        const f = regionalFilter;
        const params = new URLSearchParams();
        if (f.region) params.set('region', f.region);
        if (f.season) params.set('season', f.season);
        if (f.symptom) params.set('symptom', f.symptom);
        if (f.type) params.set('dish_type', f.type);
        if (f.geriatric) params.set('geriatric', f.geriatric);
        params.set('limit', '60');
        const data = await apiGet(`/api/recipes/regional?${params.toString()}`);
        if (!data.recipes.length) { listEl.innerHTML = `<div class="empty-state">未找到符合条件的食谱，试试调整筛选条件</div>`; return; }
        listEl.innerHTML = `<div style="font-size:12px;color:var(--text-light);margin-bottom:8px">共 ${data.count} 道（每地区×时令50道以上）</div>
            <div class="card-grid">${data.recipes.map(r=>`<div class="card" style="cursor:pointer" onclick="navigate('dietary-detail',{id:'${r.id}'})">
                <span class="card-category">${r.region} · ${r.season} · ${r.type}${proteinBadge(r)}</span>
                <div class="card-title">${r.name}</div>
                <div class="card-desc">${r.efficacy||''}</div>
                <div style="font-size:12px;color:var(--text-light);margin-top:6px">食材：${(r.ingredients||[]).join('、')}</div>
                <div style="font-size:12px;color:var(--text-light);margin-top:4px">做法：${(r.method||'').slice(0,50)}...</div>
                ${(r.geriatric_diseases||[]).length?`<div style="margin-top:6px">${geriatricChips(r.geriatric_diseases)}</div>`:''}
            </div>`).join('')}</div>`;
    } catch(e) { listEl.innerHTML = `<div class="empty-state">加载失败：${e.message}</div>`; }
}

async function renderDietaryTherapy(container) {
    const main = container || document.getElementById('main-content');
    main.innerHTML = `<h1 class="page-title">食疗药膳</h1><p class="page-subtitle">药食同源调理方案，每道均含食材、具体做法、功效与禁忌</p>
        <div class="filter-bar" id="dietary-filters"></div><div id="dietary-list"><div class="loading"><div class="loading-spinner"></div>加载中...</div></div>`;
    try {
        const data = await apiGet('/api/dietary-therapy');
        const cats = [...new Set(data.recipes.map(r=>r.category))];
        document.getElementById('dietary-filters').innerHTML = `<button class="filter-btn active" onclick="filterDietary('all')">全部 (${data.recipes.length})</button>` + cats.map(c=>`<button class="filter-btn" onclick="filterDietary('${c}')">${c} (${data.recipes.filter(r=>r.category===c).length})</button>`).join('');
        window._allRecipes = data.recipes;
        document.getElementById('dietary-list').innerHTML = renderCardGrid(data.recipes.map(r=>({...r,_category:'dietary_therapy'})));
    } catch(e) { document.getElementById('dietary-list').innerHTML = `<div class="empty-state">加载失败：${e.message}</div>`; }
}
function filterDietary(cat) {
    document.querySelectorAll('#dietary-filters .filter-btn').forEach(b=>b.classList.remove('active'));
    event.target.classList.add('active');
    const all = window._allRecipes||[];
    document.getElementById('dietary-list').innerHTML = renderCardGrid((cat==='all'?all:all.filter(r=>r.category===cat)).map(r=>({...r,_category:'dietary_therapy'})));
}

async function renderDietaryDetail() {
    const main = document.getElementById('main-content'); const id = currentData.id;
    main.innerHTML = `<div class="loading"><div class="loading-spinner"></div>加载中...</div>`;
    try {
        const r = await apiGet(`/api/dietary-therapy/${id}`);
        let html = `<button class="btn btn-back" onclick="navigate('dietary')">← 返回列表</button><div class="detail-container"><div class="detail-header"><h1 class="detail-title">${r.name}</h1><div class="detail-meta"><span class="card-category">${r.category || (r.region ? (r.region+' · '+r.season+' · '+r.type) : '')}</span></div></div>`;
        html += `<div class="detail-section"><div class="detail-section-title">🍽️ 食材</div><ul class="detail-list">${(r.ingredients||[]).map(i=>`<li>${i}</li>`).join('')}</ul></div>`;
        html += `<div class="detail-section"><div class="detail-section-title">👨‍🍳 具体做法</div><p class="detail-text">${r.method}</p></div>`;
        html += `<div class="detail-section"><div class="detail-section-title">✨ 功效</div><p class="detail-text">${r.efficacy}</p></div>`;
        if (r.suitable_for?.length) html += `<div class="detail-section"><div class="detail-section-title">✅ 适合人群</div><div class="food-badges">${r.suitable_for.map(s=>`<span class="food-badge food-good">${s}</span>`).join('')}</div></div>`;
        html += proteinSection(r);
        if (r.taboo?.length) html += `<div class="warning-box"><div class="warning-box-title">⚠️ 禁忌</div><ul class="detail-list">${r.taboo.map(t=>`<li>${t}</li>`).join('')}</ul></div>`;
        html += geriatricSection(r);
        html += `<div style="margin-top:24px"><button class="btn btn-primary" onclick="navigate('shop',{q:'${r.name}'})">🛒 购买此食谱食材套装</button></div>`;
        html += '</div>';
        main.innerHTML = html;
    } catch(e) { main.innerHTML = `<div class="empty-state">加载失败：${e.message}</div>`; }
}

async function renderFoods(container) {
    const main = container || document.getElementById('main-content');
    main.innerHTML = `<h1 class="page-title">食物百科</h1><p class="page-subtitle">了解食物的性味归经、功效与食用禁忌，可直接购买</p>
        <div class="search-box"><span class="search-icon">🔍</span><input type="text" class="search-input" id="food-search" placeholder="搜索食物名称..." autocomplete="off"><div class="search-suggestions" id="food-suggestions"></div></div>
        <div id="food-list"><div class="loading"><div class="loading-spinner"></div>加载中...</div></div>`;
    setupSearch(document.getElementById('food-search'), document.getElementById('food-suggestions'));
    try {
        const data = await apiGet('/api/foods');
        document.getElementById('food-list').innerHTML = renderCardGrid(data.foods.map(f=>({...f,_category:'foods'})));
    } catch(e) { document.getElementById('food-list').innerHTML = `<div class="empty-state">加载失败：${e.message}</div>`; }
}

async function renderFoodDetail() {
    const main = document.getElementById('main-content'); const name = currentData.name;
    main.innerHTML = `<div class="loading"><div class="loading-spinner"></div>加载中...</div>`;
    try {
        const f = await apiGet(`/api/foods/${encodeURIComponent(name)}`);
        let html = `<button class="btn btn-back" onclick="navigate('foods')">← 返回列表</button><div class="detail-container"><div class="detail-header"><h1 class="detail-title">${f.name}</h1><div class="detail-meta"><span class="card-category">${f.category||''}</span><span class="card-category">性${f.nature||''}</span><span class="card-category">味${f.flavor||''}</span><span class="card-category">归${f.meridian||''}</span></div></div>`;
        html += `<div class="detail-section"><div class="detail-section-title">✨ 功效</div><p class="detail-text">${f.efficacy||''}</p></div>`;
        if (f.suitable_for?.length) html += `<div class="detail-section"><div class="detail-section-title">✅ 适合人群</div><div class="food-badges">${f.suitable_for.map(s=>`<span class="food-badge food-good">${s}</span>`).join('')}</div></div>`;
        if (f.taboo?.length) html += `<div class="warning-box"><div class="warning-box-title">⚠️ 食用禁忌</div><ul class="detail-list">${f.taboo.map(t=>`<li>${t}</li>`).join('')}</ul></div>`;
        if (f.nutrition) html += `<div class="detail-section"><div class="detail-section-title">📊 营养价值</div><p class="detail-text">${f.nutrition}</p></div>`;
        html += geriatricSection(f);
        html += `<div style="margin-top:24px"><button class="btn btn-primary" onclick="navigate('shop',{q:'${f.name}'})">🛒 立即购买</button></div>`;
        html += '</div>';
        main.innerHTML = html;
    } catch(e) { main.innerHTML = `<div class="empty-state">加载失败：${e.message}</div>`; }
}

// 体质辨识（保持原有逻辑）
let constitutionAnswers = {}, constitutionQuestions = [], currentQuestionIndex = 0;
async function renderConstitution(container) {
    const main = container || document.getElementById('main-content');
    main.innerHTML = `<h1 class="page-title">中医体质辨识</h1><p class="page-subtitle">基于国家标准《中医体质分类与判定》，通过问卷评估您的体质类型</p><div class="constitution-quiz" id="constitution-quiz"><div class="loading"><div class="loading-spinner"></div>加载问卷中...</div></div>`;
    try { const data = await apiGet('/api/constitution/questions'); constitutionQuestions=data.questions; constitutionAnswers={}; currentQuestionIndex=0; renderConstitutionQuestion(); } catch(e) { document.getElementById('constitution-quiz').innerHTML=`<div class="empty-state">加载失败：${e.message}</div>`; }
}
function renderConstitutionQuestion() {
    const q = document.getElementById('constitution-quiz'); if(!q)return;
    const item = constitutionQuestions[currentQuestionIndex]; const progress = ((currentQuestionIndex+1)/constitutionQuestions.length)*100;
    const selected = constitutionAnswers[item.id];
    q.innerHTML = `<div class="quiz-progress"><div class="quiz-progress-bar" style="width:${progress}%"></div></div>
        <div style="text-align:right;color:var(--text-light);margin-bottom:12px;font-size:14px">第 ${currentQuestionIndex+1} / ${constitutionQuestions.length} 题<span style="margin-left:8px" class="card-category">${item.constitution}</span></div>
        <div class="quiz-question">${item.question}</div>
        <div class="quiz-options">${item.options.map(opt=>`<div class="quiz-option ${selected===opt?'selected':''}" onclick="selectConstitutionAnswer(${item.id},'${opt}')">${opt}</div>`).join('')}</div>
        <div class="quiz-nav"><button class="btn btn-outline" onclick="prevQuestion()" ${currentQuestionIndex===0?'disabled style="opacity:0.5;cursor:not-allowed"':''}>← 上一题</button>${currentQuestionIndex===constitutionQuestions.length-1?`<button class="btn btn-primary" onclick="submitConstitution()">提交评估 ✓</button>`:`<button class="btn btn-primary" onclick="nextQuestion()">下一题 →</button>`}</div>`;
}
function selectConstitutionAnswer(qid, ans) { constitutionAnswers[qid]=ans; renderConstitutionQuestion(); }
function nextQuestion() { if(currentQuestionIndex<constitutionQuestions.length-1){currentQuestionIndex++;renderConstitutionQuestion();} }
function prevQuestion() { if(currentQuestionIndex>0){currentQuestionIndex--;renderConstitutionQuestion();} }
async function submitConstitution() {
    const answered = Object.keys(constitutionAnswers).length;
    if(answered < constitutionQuestions.length*0.5){showToast(`请至少回答一半以上题目（当前 ${answered}/${constitutionQuestions.length}）`);return;}
    const q = document.getElementById('constitution-quiz'); q.innerHTML=`<div class="loading"><div class="loading-spinner"></div>评估中...</div>`;
    try {
        const answers = Object.entries(constitutionAnswers).map(([qid,ans])=>({question_id:parseInt(qid),answer:ans}));
        const result = await apiPost('/api/constitution/assess',{answers});
        window._constitutionResult = result; navigate('constitution-result');
    } catch(e) { q.innerHTML=`<div class="empty-state">评估失败：${e.message}</div>`; }
}
function renderConstitutionResult() {
    const main = document.getElementById('main-content'); const result = window._constitutionResult;
    if(!result){navigate('constitution');return;}
    const jc = {'是':'judgment-yes','倾向是':'judgment-tendency','倾向否':'judgment-no','否':'judgment-no','无法判定':'judgment-no'};
    main.innerHTML = `<button class="btn btn-back" onclick="navigate('constitution')">← 重新测评</button><div class="detail-container"><div class="detail-header"><h1 class="detail-title">体质评估结果</h1><p class="detail-text" style="margin-top:8px">${result.summary}</p></div>
        <div class="detail-section"><div class="detail-section-title">📊 各体质得分</div>${Object.entries(result.scores).map(([name,data])=>`<div class="result-card"><div class="result-score"><span class="result-name">${name}</span><span class="result-value">${data.converted_score}</span></div><div class="result-bar"><div class="result-bar-fill" style="width:${data.converted_score}%"></div></div><span class="result-judgment ${jc[data.judgment]||'judgment-no'}">${data.judgment}</span><span style="font-size:12px;color:var(--text-light);margin-left:8px">已答 ${data.answered_count}/${data.total_count} 题</span></div>`).join('')}</div>
        <div class="warning-box"><div class="warning-box-title">⚠️ 说明</div><p>本评估基于国家标准《中医体质分类与判定》，结果仅供参考。如需准确的体质辨识和调理方案，请咨询专业中医师。</p></div></div>`;
}

async function renderSeasonal(container) {
    const main = container || document.getElementById('main-content');
    const seasons = [{name:'春季',icon:'🌸'},{name:'夏季',icon:'☀️'},{name:'秋季',icon:'🍂'},{name:'冬季',icon:'❄️'}];
    main.innerHTML = `<h1 class="page-title">节气养生</h1><p class="page-subtitle">顺应四时变化，掌握四季养生要点，含推荐食谱与具体做法</p>
        <div style="display:flex;gap:8px;margin-bottom:14px;flex-wrap:wrap">
            <button class="btn btn-primary" onclick="navigate('solar-term',{})">🌓 24节气详解（含三候）</button>
            <button class="btn btn-outline" onclick="navigate('tcm-theory',{})">📖 中医养生理论</button>
        </div>
        <div class="season-tabs">${seasons.map((s,i)=>`<div class="season-tab ${i===0?'active':''}" onclick="selectSeason('${s.name}',this)"><span class="season-tab-icon">${s.icon}</span><span class="season-tab-name">${s.name}</span></div>`).join('')}</div>
        <div id="season-content"><div class="loading"><div class="loading-spinner"></div>加载中...</div></div>`;
    loadSeason('春季');
}
function selectSeason(season, el) { document.querySelectorAll('.season-tab').forEach(t=>t.classList.remove('active')); el.classList.add('active'); loadSeason(season); }
async function loadSeason(season) {
    const c = document.getElementById('season-content'); c.innerHTML=`<div class="loading"><div class="loading-spinner"></div>加载中...</div>`;
    try {
        const data = await apiGet('/api/seasonal',{season});
        if(!data||!data.season){c.innerHTML=`<div class="empty-state">暂无数据</div>`;return;}
        c.innerHTML = `<div class="detail-container"><div class="detail-header"><h1 class="detail-title">${data.season}养生</h1><div class="detail-meta">${(data.solar_terms||[]).map(t=>`<span class="card-category">${t}</span>`).join('')}</div></div>
            <div class="detail-section"><div class="detail-section-title">🌿 养生原则</div><p class="detail-text">${data.health_principle}</p></div>
            <div class="detail-section"><div class="detail-section-title">🍽️ 饮食建议</div><p class="detail-text">${data.dietary_advice}</p></div>
            <div class="detail-section"><div class="detail-section-title">🏠 生活起居</div><p class="detail-text">${data.lifestyle_advice}</p></div>
            <div class="detail-section"><div class="detail-section-title">🏃 运动建议</div><p class="detail-text">${data.exercise_advice}</p></div>
            ${data.common_issues?.length?`<div class="detail-section"><div class="detail-section-title">⚠️ 常见问题</div><div class="food-badges">${data.common_issues.map(i=>`<span class="food-badge food-bad">${i}</span>`).join('')}</div></div>`:''}
            ${data.recommended_recipes?.length?`<div class="detail-section"><div class="detail-section-title">🍲 推荐食谱（含具体做法）</div><div class="food-badges">${data.recommended_recipes.map(r=>`<span class="food-badge food-good" style="cursor:pointer" onclick="navigate('dietary',{})">${r}</span>`).join('')}</div><div style="margin-top:12px"><button class="btn btn-primary" onclick="navigate('shop',{q:'${data.season}'})">🛒 购买${data.season}养生食材</button></div></div>`:''}
            </div>`;
    } catch(e) { c.innerHTML=`<div class="empty-state">加载失败：${e.message}</div>`; }
}

async function renderSolarTermDetail() {
    const main = document.getElementById('main-content');
    const termId = currentData.id || '';
    main.innerHTML = `<h1 class="page-title">二十四节气</h1><p class="page-subtitle">每个节气含三候（前/中/后各5天），对应自然变化与人体感受</p><div id="solar-term-content"><div class="loading"><div class="loading-spinner"></div>加载中...</div></div>`;
    try {
        const data = await apiGet('/api/calendar/solar-terms');
        const terms = data.solar_terms || [];
        // 若指定节气则展示详情，否则展示24节气卡片列表
        if (termId) {
            const t = terms.find(x => x.id === termId);
            if (t) { main.innerHTML = renderSolarTermDetailPage(t); return; }
        }
        const order = ['立春','雨水','惊蛰','春分','清明','谷雨','立夏','小满','芒种','夏至','小暑','大暑','立秋','处暑','白露','秋分','寒露','霜降','立冬','小雪','大雪','冬至','小寒','大寒'];
        const ordered = order.map(n => terms.find(t=>t.name===n)).filter(Boolean);
        const seasonMap = {春季:0, 夏季:1, 秋季:2, 冬季:3};
        const seasonGroups = {};
        ordered.forEach(t => { const s = seasonMap[t.season]!==undefined?t.season:'其他'; (seasonGroups[s]=seasonGroups[s]||[]).push(t); });
        let html = '<div class="card-grid" style="grid-template-columns:repeat(auto-fill,minmax(280px,1fr))">';
        ordered.forEach(t => {
            const sanhouShort = (t.sanhou||[]).map(s=>`<span style="display:inline-block;background:var(--bg-secondary);padding:2px 8px;border-radius:10px;margin:2px;font-size:12px">${s.name}</span>`).join('');
            html += `<div class="card" style="cursor:pointer" onclick="navigate('solar-term',{id:'${t.id}'})">
                <span class="card-category">${t.season||''} · ${t.approx_date||''}</span>
                <div class="card-title">${t.name} <span style="font-size:12px;color:var(--text-light)">${t.meaning||''}</span></div>
                <div class="card-desc" style="font-size:12px">${sanhouShort}</div>
                <div style="font-size:12px;color:var(--text-light);margin-top:6px">${t.dietary_advice||''}</div>
            </div>`;
        });
        html += '</div>';
        document.getElementById('solar-term-content').innerHTML = html;
    } catch(e) { document.getElementById('solar-term-content').innerHTML = `<div class="empty-state">加载失败：${e.message}</div>`; }
}

function renderSolarTermDetailPage(t) {
    const sanhouHtml = (t.sanhou||[]).map(s=>`<div style="background:var(--bg-secondary);border-radius:10px;padding:10px 14px;margin-bottom:8px">
        <div style="font-weight:600;color:var(--secondary);font-size:13px">${s.period||''} · ${s.name}</div>
        <div style="font-size:13px;color:var(--text);margin-top:4px">${s.description||''}</div></div>`).join('');
    return `<button class="btn btn-back" onclick="navigate('solar-term')">← 返回24节气</button>
        <div class="detail-container">
            <div class="detail-header"><h1 class="detail-title">${t.name}</h1><div class="detail-meta"><span class="card-category">${t.season||''}</span><span class="card-category">${t.approx_date||''}</span><span class="card-category">${t.position||''}</span></div>
            <p class="detail-text" style="margin-top:8px">${t.meaning||''}</p></div>
            ${t.sanhou?.length?`<div class="detail-section"><div class="detail-section-title">🌓 三候（每候5天）</div>${sanhouHtml}</div>`:''}
            <div class="detail-section"><div class="detail-section-title">🍃 自然界变化</div><p class="detail-text">${t.nature_change||''}</p></div>
            <div class="detail-section"><div class="detail-section-title">🧍 人体感受</div><p class="detail-text">${t.body_feel||''}</p></div>
            <div class="detail-section"><div class="detail-section-title">🥗 饮食调整</div><p class="detail-text">${t.dietary_advice||''}</p></div>
            <div class="detail-section"><div class="detail-section-title">🏡 起居调养</div><p class="detail-text">${t.life_advice||''}</p></div>
            <div class="detail-section"><div class="detail-section-title">🏃 运动建议</div><p class="detail-text">${t.exercise_advice||''}</p></div>
            ${t.taboo?`<div class="warning-box"><div class="warning-box-title">⚠️ 禁忌</div><p>${t.taboo}</p></div>`:''}
            ${t.recipes?.length?`<div class="detail-section"><div class="detail-section-title">🍲 本节气食疗</div><div class="food-badges">${t.recipes.map(r=>`<span class="food-badge food-good">${r}</span>`).join('')}</div></div>`:''}
        </div>`;
}

async function renderTcmTheory() {
    const main = document.getElementById('main-content');
    main.innerHTML = `<h1 class="page-title">中医养生理论</h1><p class="page-subtitle">治未病、五运六气、阴阳五行、气血阴阳、月相养生等中医理论精华</p><div id="tcm-content"><div class="loading"><div class="loading-spinner"></div>加载中...</div></div>`;
    try {
        const data = await apiGet('/api/calendar/tcm-theory');
        const theory = data.theory || {};
        let html = '';
        // 治未病
        const zw = theory.zhiweibing || {};
        html += `<div class="card" style="cursor:default"><span class="card-category">核心思想</span><div class="card-title">${zw.title||'治未病'}</div><div class="card-desc">${zw.core||''}</div>
            ${(zw.levels||[]).map(l=>`<div style="font-size:13px;margin-top:6px"><b style="color:var(--secondary)">${l.name}</b>：${l.desc}</div>`).join('')}
            ${(zw.key_points||[]).map(k=>`<div style="font-size:12px;color:var(--text-light);margin-top:4px">• ${k}</div>`).join('')}</div>`;
        // 五运六气
        const wy = theory.wuyunliuqi || {};
        html += `<div class="card" style="cursor:default"><span class="card-category">天人相应</span><div class="card-title">${wy.title||'五运六气'}</div><div class="card-desc">${wy.core||''}</div>
            <div style="font-size:13px;margin-top:6px"><b style="color:var(--secondary)">${wy.wuyun?.title||'五运'}</b>：${wy.wuyun?.desc||''} ${wy.wuyun?.content||''}</div>
            <div style="font-size:13px;margin-top:6px"><b style="color:var(--secondary)">${wy.liuqi?.title||'六气'}</b>：${wy.liuqi?.desc||''} ${wy.liuqi?.content||''}</div>
            ${wy.sixty_jiazi?`<div style="font-size:13px;margin-top:6px"><b style="color:var(--secondary)">六十甲子</b>：${wy.sixty_jiazi}</div>`:''}
            ${(wy.key_ideas||[]).map(k=>`<div style="font-size:12px;color:var(--text-light);margin-top:4px">• ${k}</div>`).join('')}
            ${wy.application?`<div style="font-size:12px;color:var(--primary);margin-top:6px">💡 ${wy.application}</div>`:''}</div>`;
        // 阴阳五行
        const yx = theory.yin_yang_wuxing || {};
        html += `<div class="card" style="cursor:default"><span class="card-category">理论基础</span><div class="card-title">${yx.title||'阴阳五行'}</div><div class="card-desc">${yx.core||''}</div>
            <div style="font-size:13px;margin-top:6px"><b style="color:var(--secondary)">阴阳</b>：${yx.yinyang||''}</div>
            <div style="font-size:13px;margin-top:6px"><b style="color:var(--secondary)">五行</b>：${yx.wuxing||''}</div>
            <div style="font-size:13px;margin-top:6px"><b style="color:var(--secondary)">生克</b>：${yx.wuxing_shengke||''}</div>
            ${yx.application?`<div style="font-size:12px;color:var(--primary);margin-top:6px">💡 ${yx.application}</div>`:''}</div>`;
        // 气血阴阳
        const qb = theory.qi_blood_yin_yang || {};
        html += `<div class="card" style="cursor:default"><span class="card-category">生理基础</span><div class="card-title">${qb.title||'气血阴阳'}</div><div class="card-desc">${qb.core||''}</div>
            <div style="font-size:13px;margin-top:6px"><b style="color:var(--secondary)">气</b>：${qb.qi||''}</div>
            <div style="font-size:13px;margin-top:6px"><b style="color:var(--secondary)">血</b>：${qb.blood||''}</div>
            <div style="font-size:13px;margin-top:6px"><b style="color:var(--secondary)">阴</b>：${qb.yin||''}</div>
            <div style="font-size:13px;margin-top:6px"><b style="color:var(--secondary)">阳</b>：${qb.yang||''}</div></div>`;
        // 月相养生
        html += `<div class="card" style="cursor:default"><span class="card-category">月亮与人体</span><div class="card-title">月相养生</div><div class="card-desc">月亮圆缺（朔望）通过引力与地磁影响人体气血运行</div>
            ${(data.moon_phases||[]).map(m=>`<div style="font-size:13px;margin-top:6px"><b style="color:var(--secondary)">${m.phase}（${m.lunar_day}）</b>：${m.moon_effect||''}</div>
            <div style="font-size:12px;color:var(--text-light);margin-top:2px">💡 ${m.health_advice||''}</div>`).join('')}</div>`;
        document.getElementById('tcm-content').innerHTML = `<div class="card-grid">${html}</div>`;
    } catch(e) { document.getElementById('tcm-content').innerHTML = `<div class="empty-state">加载失败：${e.message}</div>`; }
}

async function renderPrevention() {
    const main = document.getElementById('main-content');
    main.innerHTML = `<h1 class="page-title">预防保健</h1><p class="page-subtitle">日常健康管理与疾病预防知识</p><div id="prevention-list"><div class="loading"><div class="loading-spinner"></div>加载中...</div></div>`;
    try {
        const data = await apiGet('/api/prevention');
        let h = '<div class="card-grid">';
        data.prevention.forEach(p => { h += `<div class="card" style="cursor:default" onclick="event.stopPropagation()"><span class="card-category">${p.category}</span><div class="card-title">${p.title}</div><div class="card-desc">${p.content}</div>${p.key_points?.length?`<div class="card-tags">${p.key_points.map(k=>`<span class="card-tag">${k}</span>`).join('')}</div>`:''}${(p.geriatric_diseases||[]).length?`<div style="margin-top:6px">${geriatricChips(p.geriatric_diseases)}</div>`:''}</div>`; });
        h += '</div>'; document.getElementById('prevention-list').innerHTML = h;
    } catch(e) { document.getElementById('prevention-list').innerHTML = `<div class="empty-state">加载失败：${e.message}</div>`; }
}

// ==================== 健康商城 ====================
async function renderShop() {
    const main = document.getElementById('main-content');
    const q = currentData.q || '';
    window._shopMode = 'health';      // 排列方式：health=老年病/中医辩证, material=材料类型
    window._shopBundleFilter = 'all'; // 是否套装：all/single/bundle
    window._shopDisease = currentData.d || 'all';
    window._shopMaterial = 'all';
    main.innerHTML = `<h1 class="page-title">优选食材</h1><p class="page-subtitle">单品与食谱套装双模式 · 按老年病/中医辩证 或 材料类型 分类排列</p>
        <div class="search-box"><span class="search-icon">🔍</span><input type="text" class="search-input" id="shop-search" value="${q}" placeholder="搜索商品..." autocomplete="off"></div>
        <div class="shop-sorter">
            <div class="sorter-row">
                <div class="sorter-label">排列方式</div>
                <div class="sorter-options" id="shop-mode-toggle">
                    <button class="sorter-opt active" data-opt="health" onclick="setShopMode('health')"><span class="sorter-opt-icon">🏥</span><span class="sorter-opt-text"><b>老年病 / 中医辩证</b><em>按常见老年病与中医证型分类</em></span></button>
                    <button class="sorter-opt" data-opt="material" onclick="setShopMode('material')"><span class="sorter-opt-icon">🌾</span><span class="sorter-opt-text"><b>材料类型</b><em>按食材类别（五谷杂粮/海产等）</em></span></button>
                </div>
            </div>
            <div class="sorter-row">
                <div class="sorter-label">商品类型</div>
                <div class="sorter-options sorter-options-sm" id="shop-bundle-toggle">
                    <button class="sorter-opt active" data-opt="all" onclick="setShopBundleFilter('all')"><span class="sorter-opt-text"><b>全部</b></span></button>
                    <button class="sorter-opt" data-opt="single" onclick="setShopBundleFilter('single')"><span class="sorter-opt-text"><b>仅单品</b></span></button>
                    <button class="sorter-opt" data-opt="bundle" onclick="setShopBundleFilter('bundle')"><span class="sorter-opt-text"><b>仅套装</b></span></button>
                </div>
            </div>
        </div>
        <div class="shop-filter-wrap"><div class="shop-filter-label">分类筛选</div><div class="shop-filter-chips" id="shop-filters"><div class="loading"><div class="loading-spinner"></div>加载分类...</div></div></div>
        <div id="shop-products"><div class="loading"><div class="loading-spinner"></div>加载中...</div></div>
        <div id="shop-bundles" style="margin-top:24px"></div>`;
    document.getElementById('shop-search').addEventListener('keydown', e => { if(e.key==='Enter') navigate('shop',{q:e.target.value.trim()}); });
    try {
        const [products, bundles, cats, health] = await Promise.all([
            apiGet('/api/shop/products', q?{keyword:q}:{}),
            apiGet('/api/shop/bundles'),
            apiGet('/api/shop/products/categories'),
            apiGet('/api/shop/health-categories'),
        ]);
        window._shopProducts = products.products;
        window._shopBundles = bundles.bundles;
        window._shopCats = cats.categories||[];
        window._shopHealth = health.groups||[];
        renderShopFilters();
        applyShopView();
    } catch(e) { document.getElementById('shop-products').innerHTML = `<div class="empty-state">加载失败：${e.message}</div>`; }
}
function renderShopFilters() {
    const el = document.getElementById('shop-filters');
    if (window._shopMode === 'health') {
        const groups = window._shopHealth||[];
        const activeD = window._shopDisease;
        el.innerHTML = `<button class="shop-chip ${activeD==='all'?'active':''}" onclick="filterShopDisease('all',this)">全部<span class="chip-count">${groups.reduce((s,g)=>s+g.count,0)}</span></button>` + groups.map(g=>`<button class="shop-chip ${activeD===g.disease?'active':''}" onclick="filterShopDisease('${escHtml(g.disease)}',this)">${g.disease}<span class="chip-count">${g.count}</span></button>`).join('');
    } else {
        el.innerHTML = `<button class="shop-chip active" onclick="filterShopMaterial('all',this)">全部<span class="chip-count">${(window._shopProducts||[]).length}</span></button>` + (window._shopCats||[]).map(c=>`<button class="shop-chip" onclick="filterShopMaterial('${escHtml(c)}',this)">${c}</button>`).join('');
    }
}
function setShopMode(mode) {
    window._shopMode = mode;
    document.querySelectorAll('#shop-mode-toggle .sorter-opt').forEach(b=>b.classList.remove('active'));
    const el = document.querySelector(`#shop-mode-toggle .sorter-opt[data-opt="${mode}"]`);
    if (el) el.classList.add('active');
    window._shopDisease = 'all'; window._shopMaterial = 'all';
    renderShopFilters();
    applyShopView();
}
function setShopBundleFilter(mode) {
    window._shopBundleFilter = mode;
    document.querySelectorAll('#shop-bundle-toggle .sorter-opt').forEach(b=>b.classList.remove('active'));
    const el = document.querySelector(`#shop-bundle-toggle .sorter-opt[data-opt="${mode}"]`);
    if (el) el.classList.add('active');
    applyShopView();
}
function filterShopDisease(disease, el) {
    window._shopDisease = disease;
    document.querySelectorAll('#shop-filters .shop-chip').forEach(b=>b.classList.remove('active'));
    if (el) el.classList.add('active');
    applyShopView();
}
function filterShopMaterial(cat, el) {
    window._shopMaterial = cat;
    document.querySelectorAll('#shop-filters .shop-chip').forEach(b=>b.classList.remove('active'));
    if (el) el.classList.add('active');
    applyShopView();
}
function applyShopView() {
    const bf = window._shopBundleFilter || 'all';
    let products = window._shopProducts || [];
    let bundles = window._shopBundles || [];
    // 套装过滤
    if (bf === 'single') bundles = [];
    if (bf === 'bundle') products = [];
    // 健康模式：按老年病分组
    if (window._shopMode === 'health') {
        const disease = window._shopDisease;
        if (disease === 'all') {
            // 全部：按疾病分组展示（含单品+套装）
            const groups = window._shopHealth || [];
            const html = groups.map(g=>{
                let items = [];
                if (bf !== 'bundle') items = items.concat(g.products.map(p=>({kind:'p', data:p})));
                if (bf !== 'single') items = items.concat(g.bundles.map(b=>({kind:'b', data:b})));
                if (!items.length) return '';
                return `<h3 class="shop-group-title">${g.disease} <span class="shop-group-count">${items.length}件</span></h3><div class="card-grid">${items.map(it=>it.kind==='p'?shopProductCard(it.data):shopBundleCard(it.data)).join('')}</div>`;
            }).join('');
            document.getElementById('shop-products').innerHTML = html || `<div class="empty-state"><div class="empty-icon">🛒</div><p>暂无商品</p></div>`;
            document.getElementById('shop-bundles').innerHTML = '';
        } else {
            // 指定老年病：该病种下单品+套装
            const g = (window._shopHealth||[]).find(x=>x.disease===disease);
            let items = [];
            if (g) {
                if (bf !== 'bundle') items = items.concat(g.products.map(p=>({kind:'p', data:p})));
                if (bf !== 'single') items = items.concat(g.bundles.map(b=>({kind:'b', data:b})));
            }
            document.getElementById('shop-products').innerHTML = items.length
                ? `<h3 class="shop-group-title">${disease} <span class="shop-group-count">${items.length}件</span></h3><div class="card-grid">${items.map(it=>it.kind==='p'?shopProductCard(it.data):shopBundleCard(it.data)).join('')}</div>`
                : `<div class="empty-state"><div class="empty-icon">🛒</div><p>暂无该分类商品</p></div>`;
            document.getElementById('shop-bundles').innerHTML = '';
        }
        return;
    }
    // 材料类型模式：单品按材料分类 + 套装独立区块
    const mat = window._shopMaterial;
    const shown = mat==='all' ? products : products.filter(p=>p.category===mat);
    renderShopProducts(shown);
    document.getElementById('shop-bundles').innerHTML = bf==='single' ? '' : `<h2 style="margin-top:24px;margin-bottom:16px">📦 食谱套装（按食谱购买）</h2>${renderBundleGrid(bundles)}`;
}
function shopProductCard(p) {
    const tags = (p.health_cats||[]).slice(0,3).map(h=>`<span class="card-tag health-tag">${escHtml(h)}</span>`).join('');
    return `<div class="product-card" onclick="navigate('product-detail',{id:${p.id}})">
        <div class="product-image">${getProductEmoji(p.name)}</div>
        <div class="product-info">
            <div class="product-name">${escHtml(p.name)} <span class="card-category">${escHtml(p.category||'')}</span></div>
            <div class="product-desc">${escHtml(p.description||'')}</div>
            ${tags?`<div class="card-tags">${tags}</div>`:''}
            <div class="product-price-row"><span class="product-price">¥${p.price}</span>${p.original_price>p.price?`<span class="product-original-price">¥${p.original_price}</span>`:''}<span class="product-unit">${p.unit}</span></div>
            <button class="buy-btn" onclick="event.stopPropagation();quickAddCart(${p.id})">加入购物车</button>
        </div>
    </div>`;
}
function shopBundleCard(b) {
    const tags = (b.health_cats||[]).slice(0,3).map(h=>`<span class="card-tag health-tag">${escHtml(h)}</span>`).join('');
    return `<div class="product-card" onclick="navigate('product-detail',{bundle_id:${b.id}})">
        <div class="product-image">📦</div>
        <div class="product-info">
            <div class="product-name">${escHtml(b.name)} <span class="card-category">套装</span></div>
            <div class="product-desc">${escHtml(b.description||'')}</div>
            ${tags?`<div class="card-tags">${tags}</div>`:''}
            <div class="product-price-row"><span class="product-price">¥${b.price}</span>${b.original_price>b.price?`<span class="product-original-price">¥${b.original_price}</span>`:''}<span class="product-unit">套装</span></div>
            <button class="buy-btn" onclick="event.stopPropagation();quickAddBundle(${b.id})">加入购物车</button>
        </div>
    </div>`;
}
function renderShopProducts(products) {
    if(!products.length){document.getElementById('shop-products').innerHTML=`<div class="empty-state"><div class="empty-icon">🛒</div><p>暂无商品</p></div>`;return;}
    document.getElementById('shop-products').innerHTML = `<div class="card-grid">${products.map(shopProductCard).join('')}</div>`;
}
function renderBundleGrid(bundles) {
    if(!bundles.length) return `<div class="empty-state"><div class="empty-icon">📦</div><p>暂无套装</p></div>`;
    return `<div class="card-grid">${bundles.map(shopBundleCard).join('')}</div>`;
}
function getProductEmoji(name) {
    const map = {'枸杞':'🍒','红枣':'🫘','山药':'🥔','木耳':'🍄','燕麦':'🌾','芝麻':'🌰','核桃':'🥜','海带':'🌿','决明子':'🍵','金银花':'🌼','玫瑰':'🌹','莲子':'🫘','百合':'🌸','薏米':'🌾','当归':'🌿','黄芪':'🌿'};
    for(const k in map) if(name.includes(k)) return map[k];
    return '🥗';
}
async function quickAddCart(productId) {
    if(!requireLogin()) return;
    try { await apiPost('/api/cart',{product_id:productId,quantity:1}); showToast('已加入购物车'); refreshCartCount(); }
    catch(e) { showToast(e.message); }
}
async function quickAddBundle(bundleId) {
    if(!requireLogin()) return;
    try { await apiPost('/api/cart',{bundle_id:bundleId,quantity:1}); showToast('套装已加入购物车'); refreshCartCount(); }
    catch(e) { showToast(e.message); }
}

async function renderProductDetail() {
    const main = document.getElementById('main-content');
    const productId = currentData.id;
    const bundleId = currentData.bundle_id;
    main.innerHTML = `<div class="loading"><div class="loading-spinner"></div>加载中...</div>`;
    try {
        if (bundleId) {
            const b = await apiGet(`/api/shop/bundles/${bundleId}`);
            renderBundleDetailPage(b);
        } else {
            const p = await apiGet(`/api/shop/products/${productId}`);
            renderProductDetailPage(p);
        }
    } catch(e) { main.innerHTML = `<div class="empty-state">加载失败：${e.message}</div>`; }
}
function renderProductDetailPage(p) {
    const main = document.getElementById('main-content');
    let html = `<button class="btn btn-back" onclick="navigate('shop')">← 返回商城</button><div class="detail-container">
        <div class="product-detail-layout">
            <div class="product-detail-image">${getProductEmoji(p.name)}</div>
            <div class="product-detail-info">
                <h1>${p.name}</h1>
                <span class="card-category">${p.category||'食材'}</span>
                <div class="product-detail-price">¥${p.price} <span style="font-size:16px;color:var(--text-light)">/${p.unit}</span>${p.original_price>p.price?`<span class="product-original-price" style="margin-left:8px">¥${p.original_price}</span>`:''}</div>
                <p class="detail-text">${p.description||''}</p>
                <div style="margin-top:16px;color:var(--text-light);font-size:14px">库存：${p.stock} | 已售：${p.sales}</div>
                ${(p.health_cats||[]).length?`<div style="margin-top:12px"><div class="card-tags">${(p.health_cats||[]).map(d=>`<span class="card-tag health-tag">${escHtml(d)}</span>`).join('')}</div></div>`:''}
                <div class="action-buttons">
                    <button class="btn btn-cart" onclick="addProductToCart(${p.id})">🛒 加入购物车</button>
                    <button class="btn btn-buy-now" onclick="buyNowProduct(${p.id})">立即购买</button>
                </div>
            </div>
        </div>`;
    if (p.related_bundles?.length) {
        html += `<div class="detail-section"><div class="detail-section-title">📦 相关食谱套装（含此食材）</div><div class="card-grid">${p.related_bundles.map(b=>`<div class="product-card" onclick="navigate('product-detail',{bundle_id:${b.id}})"><div class="product-image">📦</div><div class="product-info"><div class="product-name">${b.name}</div><div class="product-price-row"><span class="product-price">¥${b.price}</span></div></div></div>`).join('')}</div></div>`;
    }
    html += '</div>';
    main.innerHTML = html;
}
function renderBundleDetailPage(b) {
    const main = document.getElementById('main-content');
    let html = `<button class="btn btn-back" onclick="navigate('shop')">← 返回商城</button><div class="detail-container">
        <div class="product-detail-layout">
            <div class="product-detail-image">📦</div>
            <div class="product-detail-info">
                <h1>${b.name}</h1>
                <span class="card-category">食谱套装</span>
                <div class="product-detail-price">¥${b.price} <span style="font-size:16px;color:var(--text-light)">/套装</span>${b.original_price>b.price?`<span class="product-original-price" style="margin-left:8px">¥${b.original_price}</span>`:''}</div>
                <p class="detail-text">${b.description||''}</p>
                <div class="bundle-items-list"><div style="font-weight:600;margin-bottom:8px">📋 套装包含：</div>${(b.items||[]).map(item=>`<div class="bundle-item"><span>${item.name}${item.quantity>1?` ×${item.quantity}`:''}</span></div>`).join('')}</div>
                <div style="margin-top:16px;color:var(--text-light);font-size:14px">库存：${b.stock} | 已售：${b.sales}</div>
                ${(b.health_cats||[]).length?`<div style="margin-top:12px"><div class="card-tags">${(b.health_cats||[]).map(d=>`<span class="card-tag health-tag">${escHtml(d)}</span>`).join('')}</div></div>`:''}
                <div class="action-buttons">
                    <button class="btn btn-cart" onclick="addBundleToCart(${b.id})">🛒 加入购物车</button>
                    <button class="btn btn-buy-now" onclick="buyNowBundle(${b.id})">立即购买</button>
                </div>
            </div>
        </div></div>`;
    main.innerHTML = html;
}
async function addProductToCart(id) { if(!requireLogin())return; try{await apiPost('/api/cart',{product_id:id,quantity:1});showToast('已加入购物车');refreshCartCount();}catch(e){showToast(e.message);} }
async function addBundleToCart(id) { if(!requireLogin())return; try{await apiPost('/api/cart',{bundle_id:id,quantity:1});showToast('套装已加入购物车');refreshCartCount();}catch(e){showToast(e.message);} }
async function buyNowProduct(id) { if(!requireLogin())return; try{await apiPost('/api/cart',{product_id:id,quantity:1});await refreshCartCount();navigate('cart');}catch(e){showToast(e.message);} }
async function buyNowBundle(id) { if(!requireLogin())return; try{await apiPost('/api/cart',{bundle_id:id,quantity:1});await refreshCartCount();navigate('cart');}catch(e){showToast(e.message);} }

// ==================== 购物车 ====================
async function renderCart() {
    if(!requireLogin()) return;
    const main = document.getElementById('main-content');
    main.innerHTML = `<h1 class="page-title">购物车</h1><div id="cart-content"><div class="loading"><div class="loading-spinner"></div>加载中...</div></div>`;
    try {
        const data = await apiGet('/api/cart');
        if(!data.items.length) {
            document.getElementById('cart-content').innerHTML = `<div class="empty-cart"><div class="empty-cart-icon">🛒</div><p>购物车是空的</p><button class="btn btn-primary" style="margin-top:16px" onclick="navigate('shop')">去逛逛</button></div>`;
            return;
        }
        let h = `<div class="cart-list">${data.items.map(item=>`
            <div class="cart-item-row">
                <div class="cart-item-image">${item.is_bundle?'📦':getProductEmoji(item.name||'')}</div>
                <div class="cart-item-info"><div class="cart-item-name">${item.name}</div><div class="cart-item-type">${item.type||''}</div></div>
                <div class="qty-control"><button class="qty-btn" onclick="changeCartQty(${item.id},${item.quantity-1})">−</button><span class="qty-value">${item.quantity}</span><button class="qty-btn" onclick="changeCartQty(${item.id},${item.quantity+1})">+</button></div>
                <div class="cart-item-price">¥${item.subtotal}</div>
                <div class="cart-remove" onclick="removeCartItem(${item.id})">🗑️</div>
            </div>`).join('')}</div>
        <div class="cart-summary"><div class="cart-total">合计：<span class="cart-total-amount">¥${data.total}</span></div><button class="btn btn-primary" onclick="navigate('checkout')">去结算</button></div>`;
        document.getElementById('cart-content').innerHTML = h;
    } catch(e) { document.getElementById('cart-content').innerHTML = `<div class="empty-state">加载失败：${e.message}</div>`; }
}
async function changeCartQty(id, qty) {
    try { await apiPut(`/api/cart/${id}`,{quantity:qty}); renderCart(); refreshCartCount(); } catch(e) { showToast(e.message); }
}
async function removeCartItem(id) {
    try { await apiDel(`/api/cart/${id}`); renderCart(); refreshCartCount(); } catch(e) { showToast(e.message); }
}

// ==================== 结算与订单 ====================
async function renderCheckout() {
    if(!requireLogin()) return;
    const main = document.getElementById('main-content');
    main.innerHTML = `<h1 class="page-title">确认订单</h1><div id="checkout-content"><div class="loading"><div class="loading-spinner"></div>加载中...</div></div>`;
    try {
        const [cart, addresses] = await Promise.all([apiGet('/api/cart'), apiGet('/api/user/addresses')]);
        if(!cart.items.length) { navigate('cart'); return; }
        const addr = addresses.addresses?.[0] || {};
        document.getElementById('checkout-content').innerHTML = `
            <div class="detail-container">
                <div class="detail-section"><div class="detail-section-title">📍 收货地址</div>
                    <div class="form-group"><label class="form-label">收货人</label><input class="form-input" id="co-name" value="${addr.name||''}"></div>
                    <div class="form-group"><label class="form-label">电话</label><input class="form-input" id="co-phone" value="${addr.phone||''}"></div>
                    <div class="form-group"><label class="form-label">省份</label><input class="form-input" id="co-province" value="${addr.province||''}"></div>
                    <div class="form-group"><label class="form-label">城市</label><input class="form-input" id="co-city" value="${addr.city||''}"></div>
                    <div class="form-group"><label class="form-label">区县</label><input class="form-input" id="co-district" value="${addr.district||''}"></div>
                    <div class="form-group"><label class="form-label">详细地址</label><input class="form-input" id="co-detail" value="${addr.detail||''}"></div>
                </div>
                <div class="detail-section"><div class="detail-section-title">🛒 商品清单</div>
                    ${cart.items.map(item=>`<div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid var(--border)"><span>${item.name} × ${item.quantity}</span><span>¥${item.subtotal}</span></div>`).join('')}
                    <div style="display:flex;justify-content:space-between;padding:12px 0;font-weight:700;font-size:18px"><span>合计</span><span style="color:#e74c3c">¥${cart.total}</span></div>
                </div>
                <div class="form-group"><label class="form-label">备注</label><input class="form-input" id="co-remark" placeholder="选填"></div>
                <button class="btn btn-primary" style="width:100%;padding:14px;font-size:16px" onclick="submitOrder()">提交订单</button>
            </div>`;
    } catch(e) { document.getElementById('checkout-content').innerHTML = `<div class="empty-state">加载失败：${e.message}</div>`; }
}
async function submitOrder() {
    const name = document.getElementById('co-name').value;
    const phone = document.getElementById('co-phone').value;
    if(!name||!phone){showToast('请填写收货人和电话');return;}
    try {
        const order = await apiPost('/api/orders',{
            name, phone,
            province: document.getElementById('co-province').value,
            city: document.getElementById('co-city').value,
            district: document.getElementById('co-district').value,
            detail: document.getElementById('co-detail').value,
            remark: document.getElementById('co-remark').value,
        });
        showToast('订单创建成功');
        await apiPost(`/api/orders/${order.id}/pay`);
        showToast('支付成功！');
        await refreshCartCount();
        navigate('order-detail',{id:order.id});
    } catch(e) { showToast(e.message); }
}

async function renderOrders() {
    if(!requireLogin()) return;
    const main = document.getElementById('main-content');
    main.innerHTML = `<h1 class="page-title">我的订单</h1><div id="orders-content"><div class="loading"><div class="loading-spinner"></div>加载中...</div></div>`;
    try {
        const data = await apiGet('/api/orders');
        if(!data.orders.length) { document.getElementById('orders-content').innerHTML = `<div class="empty-state"><div class="empty-icon">📋</div><p>暂无订单</p><button class="btn btn-primary" style="margin-top:16px" onclick="navigate('shop')">去购物</button></div>`; return; }
        document.getElementById('orders-content').innerHTML = `<div class="cart-list">${data.orders.map(o=>`
            <div class="cart-item-row" style="cursor:pointer" onclick="navigate('order-detail',{id:${o.id}})">
                <div style="flex:1"><div style="font-weight:600">订单号：${o.order_no}</div><div style="font-size:12px;color:var(--text-light);margin-top:4px">${o.created_at?.substring(0,16)||''} | ${o.items?.length||0}件商品</div></div>
                <div style="text-align:right"><div style="font-weight:700;color:#e74c3c">¥${o.total_amount}</div><span class="status-badge status-${o.status}">${o.status}</span></div>
            </div>`).join('')}</div>`;
    } catch(e) { document.getElementById('orders-content').innerHTML = `<div class="empty-state">加载失败：${e.message}</div>`; }
}

async function renderOrderDetail() {
    if(!requireLogin()) return;
    const main = document.getElementById('main-content'); const id = currentData.id;
    main.innerHTML = `<div class="loading"><div class="loading-spinner"></div>加载中...</div>`;
    try {
        const o = await apiGet(`/api/orders/${id}`);
        main.innerHTML = `<button class="btn btn-back" onclick="navigate('orders')">← 返回订单列表</button><div class="detail-container">
            <div class="detail-header"><h1 class="detail-title">订单详情</h1><div class="detail-meta"><span class="card-category">订单号：${o.order_no}</span><span class="status-badge status-${o.status}">${o.status}</span></div></div>
            <div class="detail-section"><div class="detail-section-title">📍 收货信息</div><p class="detail-text">${o.shipping_name} ${o.shipping_phone}<br>${o.shipping_address}</p></div>
            ${o.tracking_number?`<div class="detail-section"><div class="detail-section-title">📦 物流信息</div><p class="detail-text">物流公司：${o.shipping_company||'待填写'}<br>运单号：${o.tracking_number}<br>${o.shipped_at?'发货时间：'+o.shipped_at.substring(0,19):''}</p></div>`:''}
            ${o.admin_note?`<div class="detail-section"><div class="detail-section-title">💬 商家备注</div><p class="detail-text" style="background:var(--bg);padding:12px;border-radius:8px">${o.admin_note}</p></div>`:''}
            <div class="detail-section"><div class="detail-section-title">🛒 商品清单</div>${(o.items||[]).map(item=>`<div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid var(--border)"><span>${item.name} × ${item.quantity}</span><span>¥${item.subtotal||(item.price*item.quantity)}</span></div>`).join('')}<div style="display:flex;justify-content:space-between;padding:12px 0;font-weight:700;font-size:18px"><span>合计</span><span style="color:#e74c3c">¥${o.total_amount}</span></div></div>
            ${o.remark?`<div class="detail-section"><div class="detail-section-title">📝 备注</div><p class="detail-text">${o.remark}</p></div>`:''}
            <div class="detail-section"><div class="detail-section-title">📅 订单时间</div><p class="detail-text">创建：${o.created_at?.substring(0,19)||''}<br>${o.paid_at?'支付：'+o.paid_at.substring(0,19):''}<br>${o.shipped_at?'发货：'+o.shipped_at.substring(0,19):''}<br>${o.completed_at?'完成：'+o.completed_at.substring(0,19):''}</p></div>
            </div>`;
    } catch(e) { main.innerHTML = `<div class="empty-state">加载失败：${e.message}</div>`; }
}

// ==================== 用户中心 ====================
async function renderUserCenter() {
    if(!requireLogin()) return;
    const main = document.getElementById('main-content');
    const u = currentUser;
    const initial = (u.nickname||'U').charAt(0);
    const menus = [
        {key:'profile',label:'👤 个人档案'},
        {key:'stats',label:'📊 数据概览'},
        {key:'orders',label:'📋 我的订单'},
        {key:'messages',label:'🔔 消息通知'},
        {key:'points',label:'⭐ 我的积分'},
        {key:'downline',label:'👥 我的团队'},
        {key:'invite',label:'🎁 邀请分享'},
        {key:'address',label:'📍 收货地址'},
    ];
    main.innerHTML = `<h1 class="page-title">用户中心</h1><div class="user-center-grid">
        <div class="user-sidebar"><div class="user-profile-card"><div class="user-profile-avatar">${initial}</div><div style="font-weight:600">${u.nickname}</div><div style="font-size:12px;color:var(--text-light);margin-top:4px">邀请码：${u.invite_code}</div>${u.is_admin?'<div style="margin-top:8px"><span class="card-category">管理员</span></div>':''}</div>
        ${menus.map(m=>`<div class="user-menu-item ${userTab===m.key?'active':''}" onclick="switchUserTab('${m.key}')">${m.label}</div>`).join('')}
        <div class="user-menu-item" onclick="logout()" style="color:#e74c3c">🚪 退出登录</div></div>
        <div class="user-content" id="user-content"><div class="loading"><div class="loading-spinner"></div>加载中...</div></div></div>`;
    renderUserTab();
}
function switchUserTab(tab) { userTab = tab; renderUserCenter(); }
async function renderUserTab() {
    const c = document.getElementById('user-content'); if(!c) return;
    if(userTab==='profile') {
        try {
            const p = await apiGet('/api/user/profile');
            const genderText = p.gender==='male'?'男':p.gender==='female'?'女':'未设置';
            c.innerHTML = `<h2 style="margin-bottom:16px">个人健康档案</h2>
                <p style="color:var(--text-light);margin-bottom:20px">完善档案后，系统将基于您的年龄、性别、居住地和体质进行精准推荐</p>
                <div class="detail-container">
                    <div class="detail-section"><div class="detail-section-title">基本信息</div>
                        <div class="form-group"><label class="form-label">出生日期</label><input type="date" class="form-input" id="pf-birthday" value="${p.birthday||''}"></div>
                        <div class="form-group"><label class="form-label">性别</label>
                            <select class="form-input" id="pf-gender">
                                <option value="">请选择</option>
                                <option value="male" ${p.gender==='male'?'selected':''}>男</option>
                                <option value="female" ${p.gender==='female'?'selected':''}>女</option>
                            </select></div>
                        <div class="form-group"><label class="form-label">长期居住地</label>
                            <select class="form-input" id="pf-region">
                                <option value="">请选择</option>
                                ${['华北','东北','华东','华中','华南','西南','西北','港澳台'].map(r=>`<option value="${r}" ${p.region===r?'selected':''}>${r}</option>`).join('')}
                            </select></div>
                        <div class="form-group"><label class="form-label">体质类型</label>
                            <div style="display:flex;gap:8px;align-items:center">
                                <input type="text" class="form-input" id="pf-constitution" value="${p.constitution_type||''}" readonly placeholder="点击右侧按钮测评">
                                <button class="btn btn-secondary" onclick="startQuickConstitution()">快速测评</button>
                            </div></div>
                        ${p.age?`<div style="padding:12px;background:var(--bg);border-radius:8px;margin-top:8px"><strong>推算年龄：</strong>${p.age}岁</div>`:''}
                        ${p.profile_completed?'<div style="margin-top:12px;color:#27ae60;font-weight:600">✅ 档案已完善，推荐将基于您的个人情况</div>':'<div style="margin-top:12px;color:#f39c12;font-weight:600">⚠️ 请完善全部信息以获得精准推荐</div>'}
                        <button class="btn btn-primary" style="width:100%;margin-top:16px" onclick="saveProfile()">保存档案</button>
                    </div>
                </div>`;
        } catch(e) { c.innerHTML=`<div class="empty-state">${e.message}</div>`; }
    } else if(userTab==='stats') {
        try { const s = await apiGet('/api/user/stats');
            c.innerHTML = `<h2 style="margin-bottom:16px">数据概览</h2><div class="stats-grid">
                <div class="stat-card"><div class="stat-card-number">${s.total_points}</div><div class="stat-card-label">累计积分</div></div>
                <div class="stat-card"><div class="stat-card-number">${s.order_count}</div><div class="stat-card-label">订单数量</div></div>
                <div class="stat-card"><div class="stat-card-number">¥${s.total_spent}</div><div class="stat-card-label">累计消费</div></div>
                <div class="stat-card"><div class="stat-card-number">${s.downline_count}</div><div class="stat-card-label">团队人数</div></div></div>`;
        } catch(e) { c.innerHTML=`<div class="empty-state">${e.message}</div>`; }
    } else if(userTab==='orders') {
        try { const data = await apiGet('/api/orders');
            if(!data.orders.length){c.innerHTML=`<div class="empty-state"><div class="empty-icon">📋</div><p>暂无订单</p></div>`;return;}
            c.innerHTML = `<h2 style="margin-bottom:16px">我的订单</h2><div class="cart-list">${data.orders.map(o=>`<div class="cart-item-row" style="cursor:pointer" onclick="navigate('order-detail',{id:${o.id}})"><div style="flex:1"><div style="font-weight:600">${o.order_no}</div><div style="font-size:12px;color:var(--text-light)">${o.created_at?.substring(0,16)}</div></div><div style="text-align:right"><div style="font-weight:700;color:#e74c3c">¥${o.total_amount}</div><span class="status-badge status-${o.status}">${o.status}</span></div></div>`).join('')}</div>`;
        } catch(e) { c.innerHTML=`<div class="empty-state">${e.message}</div>`; }
    } else if(userTab==='points') {
        try { const data = await apiGet('/api/user/points');
            c.innerHTML = `<h2 style="margin-bottom:16px">我的积分</h2><div style="font-size:32px;font-weight:700;color:var(--primary);margin-bottom:16px">${data.total_points} 积分</div><h3 style="margin-bottom:12px">积分明细</h3>${data.logs.length?data.logs.map(l=>`<div class="points-item"><div><div style="font-weight:500">${l.description}</div><div style="font-size:12px;color:var(--text-light)">${l.created_at?.substring(0,16)} | ${l.source}</div></div><div class="${l.type==='earn'?'points-earn':'points-spend'}">${l.type==='earn'?'+':''}${l.points}</div></div>`).join(''):`<div class="empty-state">暂无积分记录</div>`}`;
        } catch(e) { c.innerHTML=`<div class="empty-state">${e.message}</div>`; }
    } else if(userTab==='downline') {
        try { const data = await apiGet('/api/user/downline');
            c.innerHTML = `<h2 style="margin-bottom:16px">我的团队</h2><p style="color:var(--text-light);margin-bottom:16px">下级购买将为您赚得订单金额5%的积分，关系永久保持</p>${data.downline.length?`<div class="cart-list">${data.downline.map(u=>`<div class="cart-item-row"><div class="user-avatar">${(u.nickname||'U').charAt(0)}</div><div style="flex:1"><div style="font-weight:600">${u.nickname}</div><div style="font-size:12px;color:var(--text-light)">注册时间：${u.created_at?.substring(0,10)}</div></div></div>`).join('')}</div>`:`<div class="empty-state"><div class="empty-icon">👥</div><p>暂无团队成员</p><p style="font-size:13px">分享您的邀请码，邀请好友加入</p></div>`}`;
        } catch(e) { c.innerHTML=`<div class="empty-state">${e.message}</div>`; }
    } else if(userTab==='invite') {
        try { const data = await apiGet('/api/user/invite-qrcode');
            c.innerHTML = `<h2 style="margin-bottom:16px">邀请分享</h2><div class="invite-section"><p style="color:var(--text-light)">您的专属邀请码</p><div class="invite-code-display">${data.invite_code}</div><p style="color:var(--text-light);margin-bottom:12px">微信扫码注册加入，新用户与您永久绑定上下级关系</p><img src="${data.qrcode}" class="qrcode-display" style="margin:0 auto 16px"><p style="font-size:12px;color:var(--text-light);word-break:break-all">${data.invite_url}</p><div style="margin-top:16px"><button class="btn btn-primary" onclick="showShareModal('${data.invite_url}','邀请您加入健康养生顾问')">📤 分享给好友</button></div></div>`;
        } catch(e) { c.innerHTML=`<div class="empty-state">${e.message}</div>`; }
    } else if(userTab==='address') {
        try { const data = await apiGet('/api/user/addresses');
            c.innerHTML = `<h2 style="margin-bottom:16px">收货地址</h2>${data.addresses.length?data.addresses.map(a=>`<div class="cart-item-row"><div style="flex:1"><div style="font-weight:600">${a.name} ${a.phone} ${a.is_default?'<span class="card-category" style="margin-left:8px">默认</span>':''}</div><div style="font-size:13px;color:var(--text-light)">${a.full_address}</div></div></div>`).join(''):`<div class="empty-state">暂无收货地址，下单时可添加</div>`}`;
        } catch(e) { c.innerHTML=`<div class="empty-state">${e.message}</div>`; }
    } else if(userTab==='messages') {
        c.innerHTML = `<h2 style="margin-bottom:16px">消息通知</h2><div id="user-msg-list"><div class="loading"><div class="loading-spinner"></div>加载中...</div></div>`;
        try {
            const data = await apiGet('/api/messages?limit=10');
            const msgs = data.messages;
            const typeIcon = {promotion:'🎉', order:'📦', system:'📢'};
            document.getElementById('user-msg-list').innerHTML = msgs.length?`
                <div class="cart-list">${msgs.map(m=>`
                    <div class="cart-item-row" style="${!m.is_read?'background:#f0f9f4':''};cursor:pointer" onclick="openMessage(${m.id}, ${m.related_order_id||'null'})">
                        <div style="font-size:20px;margin-right:10px">${typeIcon[m.type]||'📢'}</div>
                        <div style="flex:1">
                            <div style="font-weight:600;font-size:14px">${m.title} ${!m.is_read?'<span style="color:#e74c3c;font-size:11px">●</span>':''}</div>
                            <div style="font-size:12px;color:var(--text-light);margin-top:2px">${m.content.substring(0,50)}${m.content.length>50?'...':''}</div>
                        </div>
                    </div>`).join('')}</div>
                <button class="btn btn-secondary" style="width:100%;margin-top:12px" onclick="navigate('messages')">查看全部消息</button>`:`<div class="empty-state">暂无消息</div>`;
        } catch(e) { document.getElementById('user-msg-list').innerHTML=`<div class="empty-state">${e.message}</div>`; }
    }
}

// ==================== 个性化推荐 ====================
async function renderRecommend() {
    const main = document.getElementById('main-content');
    const regions = ['华北','东北','华东','华中','华南','西南','西北','港澳台'];
    const seasons = ['春季','夏季','秋季','冬季'];
    const constitutions = ['平和质','气虚质','阳虚质','阴虚质','痰湿质','湿热质','血瘀质','气郁质','特禀质'];
    main.innerHTML = `<h1 class="page-title">个性化推荐</h1><p class="page-subtitle">根据您所在地区、当前季节、症状和体质，动态推荐食材与食谱</p>
        <div class="detail-container">
            <div class="form-group"><label class="form-label">所在地区</label><select class="form-select" id="rec-region"><option value="">请选择</option>${regions.map(r=>`<option value="${r}">${r}</option>`).join('')}</select></div>
            <div class="form-group"><label class="form-label">当前季节</label><select class="form-select" id="rec-season"><option value="">自动判断</option>${seasons.map(s=>`<option value="${s}">${s}</option>`).join('')}</select></div>
            <div class="form-group"><label class="form-label">体质类型</label><select class="form-select" id="rec-constitution"><option value="">请选择（可选）</option>${constitutions.map(c=>`<option value="${c}">${c}</option>`).join('')}</select></div>
            <div class="form-group"><label class="form-label">症状（逗号分隔，可选）</label><input class="form-input" id="rec-symptoms" placeholder="如：头晕,失眠,乏力"></div>
            <button class="btn btn-primary" onclick="doRecommend()">🎯 获取个性化推荐</button>
        </div>
        <div id="rec-result" style="margin-top:24px"></div>`;
}
async function doRecommend() {
    const region = document.getElementById('rec-region').value;
    const season = document.getElementById('rec-season').value;
    const constitution = document.getElementById('rec-constitution').value;
    const symptomsStr = document.getElementById('rec-symptoms').value;
    const symptoms = symptomsStr ? symptomsStr.split(/[,，]/).map(s=>s.trim()).filter(Boolean) : [];
    const c = document.getElementById('rec-result');
    c.innerHTML = `<div class="loading"><div class="loading-spinner"></div>分析中...</div>`;
    try {
        const data = await apiPost('/api/recommend',{region,season:season||undefined,symptoms,constitution:constitution||undefined});
        let h = '';
        if(data.region_profile) h += `<div class="detail-container" style="margin-bottom:20px"><div class="detail-section"><div class="detail-section-title">📍 ${data.region_profile.name}</div><p class="detail-text">气候：${data.region_profile.climate}</p><p class="detail-text">饮食重点：${data.region_profile.dietary_focus.join('、')}</p></div></div>`;
        if(data.seasonal_advice) h += `<div class="detail-container" style="margin-bottom:20px"><div class="detail-section"><div class="detail-section-title">🌸 ${data.season}养生</div><p class="detail-text">原则：${data.seasonal_advice.health_principle}</p><p class="detail-text">饮食：${data.seasonal_advice.dietary_advice}</p></div></div>`;
        if(data.recommended_foods?.length) h += `<div class="detail-container" style="margin-bottom:20px"><div class="detail-section"><div class="detail-section-title">✅ 推荐食材</div><div class="card-grid">${data.recommended_foods.map(f=>`<div class="product-card" onclick="navigate('food-detail',{name:'${f.name}'})"><div class="product-image">${getProductEmoji(f.name)}</div><div class="product-info"><div class="product-name">${f.name}</div><div class="product-desc">${f.efficacy||''}</div>${f._reasons?.length?`<div class="card-tags">${f._reasons.slice(0,2).map(r=>`<span class="card-tag">${r}</span>`).join('')}</div>`:''}<button class="buy-btn" onclick="event.stopPropagation();navigate('shop',{q:'${f.name}'})">🛒 购买</button></div></div>`).join('')}</div></div></div>`;
        if(data.recommended_recipes?.length) h += `<div class="detail-container" style="margin-bottom:20px"><div class="detail-section"><div class="detail-section-title">🍲 推荐食谱（含做法）</div><div class="card-grid">${data.recommended_recipes.map(r=>`<div class="card" onclick="navigate('dietary-detail',{id:'${r.id}'})"><span class="card-category">${r.category}</span><div class="card-title">${r.name}</div><div class="card-desc">${r.efficacy}</div>${r._reasons?.length?`<div class="card-tags">${r._reasons.slice(0,2).map(x=>`<span class="card-tag">${x}</span>`).join('')}</div>`:''}</div>`).join('')}</div></div></div>`;
        if(data.related_diseases?.length) h += `<div class="detail-container"><div class="detail-section"><div class="detail-section-title">🩺 相关健康问题</div>${renderCardGrid(data.related_diseases,true)}</div></div>`;
        if(!h) h = `<div class="empty-state">暂无推荐结果，请调整筛选条件</div>`;
        c.innerHTML = h;
    } catch(e) { c.innerHTML = `<div class="empty-state">推荐失败：${e.message}</div>`; }
}

// ==================== 分享模态框 ====================
function showShareModal(url, title) {
    const overlay = document.createElement('div');
    overlay.className = 'modal-overlay';
    overlay.id = 'share-modal';
    overlay.innerHTML = `<div class="modal"><button class="modal-close" onclick="document.getElementById('share-modal').remove()">×</button><div class="modal-title">分享到微信</div><div id="share-qrcode-area"><div class="loading"><div class="loading-spinner"></div>生成二维码中...</div></div><p class="login-hint">使用微信扫描二维码分享<br>${title||''}</p></div>`;
    document.body.appendChild(overlay);
    apiGet('/api/share/qrcode',{url,title:title||''}).then(data=>{
        document.getElementById('share-qrcode-area').innerHTML = `<img src="${data.qrcode}" class="qrcode-display">`;
    }).catch(()=>{ document.getElementById('share-qrcode-area').innerHTML = `<p style="color:#e74c3c;text-align:center">二维码生成失败</p>`; });
}

// ==================== 管理后台 ====================
async function renderAdmin() {
    if(!requireLogin()) return;
    if(!currentUser.is_admin) { showToast('需要管理员权限'); navigate('today'); return; }
    const main = document.getElementById('main-content');
    const menus = [
        {key:'dashboard',label:'📊 数据概览'},
        {key:'content',label:'📝 内容管理'},
        {key:'products',label:'🛒 商品管理'},
        {key:'bundles',label:'📦 套装管理'},
        {key:'orders',label:'📋 订单管理'},
        {key:'users',label:'👥 用户管理'},
        {key:'broadcast',label:'📢 消息广播'},
    ];
    main.innerHTML = `<h1 class="page-title">管理后台</h1><div class="admin-layout">
        <div class="admin-sidebar">${menus.map(m=>`<div class="admin-menu-item ${adminTab===m.key?'active':''}" onclick="switchAdminTab('${m.key}')">${m.label}</div>`).join('')}</div>
        <div class="admin-content" id="admin-content"><div class="loading"><div class="loading-spinner"></div>加载中...</div></div></div>`;
    renderAdminTab();
}
function switchAdminTab(tab) { adminTab = tab; renderAdmin(); }
async function renderAdminTab() {
    const c = document.getElementById('admin-content'); if(!c) return;
    if(adminTab==='dashboard') {
        try { const s = await apiGet('/api/admin/stats');
            c.innerHTML = `<h2 style="margin-bottom:16px">数据概览</h2><div class="stats-grid">
                <div class="stat-card"><div class="stat-card-number">${s.total_users}</div><div class="stat-card-label">用户总数</div></div>
                <div class="stat-card"><div class="stat-card-number">${s.total_products}</div><div class="stat-card-label">商品数量</div></div>
                <div class="stat-card"><div class="stat-card-number">${s.total_bundles}</div><div class="stat-card-label">套装数量</div></div>
                <div class="stat-card"><div class="stat-card-number">${s.total_orders}</div><div class="stat-card-label">订单总数</div></div>
                <div class="stat-card"><div class="stat-card-number">${s.paid_orders}</div><div class="stat-card-label">已支付订单</div></div>
                <div class="stat-card"><div class="stat-card-number">¥${s.total_revenue}</div><div class="stat-card-label">总收入</div></div>
                <div class="stat-card"><div class="stat-card-number">${s.total_referral_relations}</div><div class="stat-card-label">分销关系</div></div></div>`;
        } catch(e) { c.innerHTML=`<div class="empty-state">${e.message}</div>`; }
    } else if(adminTab==='content') {
        try { const cats = await apiGet('/api/admin/content/categories');
            c.innerHTML = `<h2 style="margin-bottom:16px">内容管理</h2><div class="filter-bar">${cats.map(cat=>`<button class="filter-btn" onclick="adminContentList('${cat.category}')">${cat.category} (${cat.count})</button>`).join('')}</div><div id="admin-content-list"></div>`;
        } catch(e) { c.innerHTML=`<div class="empty-state">${e.message}</div>`; }
    } else if(adminTab==='products') {
        try { const data = await apiGet('/api/admin/products');
            c.innerHTML = `<h2 style="margin-bottom:16px">商品管理</h2><button class="btn btn-primary" style="margin-bottom:16px" onclick="adminEditProduct(null)">+ 新增商品</button><table class="admin-table"><thead><tr><th>ID</th><th>名称</th><th>分类</th><th>价格</th><th>库存</th><th>销量</th><th>状态</th><th>操作</th></tr></thead><tbody>${data.products.map(p=>`<tr><td>${p.id}</td><td>${p.name}</td><td>${p.category}</td><td>¥${p.price}</td><td>${p.stock}</td><td>${p.sales}</td><td>${p.is_active?'<span class="status-badge status-paid">上架</span>':'<span class="status-badge status-cancelled">下架</span>'}</td><td><button class="admin-action-btn admin-edit" onclick="adminEditProduct(${p.id})">编辑</button><button class="admin-action-btn admin-delete" onclick="adminDeleteProduct(${p.id})">删除</button></td></tr>`).join('')}</tbody></table>`;
        } catch(e) { c.innerHTML=`<div class="empty-state">${e.message}</div>`; }
    } else if(adminTab==='bundles') {
        try { const data = await apiGet('/api/admin/bundles');
            c.innerHTML = `<h2 style="margin-bottom:16px">套装管理</h2><button class="btn btn-primary" style="margin-bottom:16px" onclick="adminEditBundle(null)">+ 新增套装</button><table class="admin-table"><thead><tr><th>ID</th><th>名称</th><th>价格</th><th>销量</th><th>状态</th><th>操作</th></tr></thead><tbody>${data.bundles.map(b=>`<tr><td>${b.id}</td><td>${b.name}</td><td>¥${b.price}</td><td>${b.sales}</td><td>${b.is_active?'<span class="status-badge status-paid">上架</span>':'<span class="status-badge status-cancelled">下架</span>'}</td><td><button class="admin-action-btn admin-edit" onclick="adminEditBundle(${b.id})">编辑</button><button class="admin-action-btn admin-delete" onclick="adminDeleteBundle(${b.id})">删除</button></td></tr>`).join('')}</tbody></table>`;
        } catch(e) { c.innerHTML=`<div class="empty-state">${e.message}</div>`; }
    } else if(adminTab==='orders') {
        try { const data = await apiGet('/api/admin/orders');
            c.innerHTML = `<h2 style="margin-bottom:16px">订单管理</h2><table class="admin-table"><thead><tr><th>ID</th><th>订单号</th><th>用户</th><th>金额</th><th>状态</th><th>物流</th><th>时间</th><th>操作</th></tr></thead><tbody>${data.orders.map(o=>`<tr><td>${o.id}</td><td>${o.order_no}</td><td>${o.user_id}</td><td>¥${o.total_amount}</td><td><span class="status-badge status-${o.status}">${o.status}</span></td><td style="font-size:12px">${o.shipping_company||''}${o.tracking_number?'<br>'+o.tracking_number:''}</td><td>${o.created_at?.substring(0,16)}</td><td><button class="admin-action-btn admin-edit" onclick="adminOrderManage(${o.id})">物流/消息</button></td></tr>`).join('')}</tbody></table>`;
        } catch(e) { c.innerHTML=`<div class="empty-state">${e.message}</div>`; }
    } else if(adminTab==='users') {
        try { const data = await apiGet('/api/admin/users');
            c.innerHTML = `<h2 style="margin-bottom:16px">用户管理</h2><table class="admin-table"><thead><tr><th>ID</th><th>昵称</th><th>邀请码</th><th>积分</th><th>管理员</th><th>注册时间</th><th>操作</th></tr></thead><tbody>${data.users.map(u=>`<tr><td>${u.id}</td><td>${u.nickname}</td><td>${u.invite_code}</td><td>${u.total_points}</td><td>${u.is_admin?'<span class="status-badge status-paid">是</span>':'否'}</td><td>${u.created_at?.substring(0,10)}</td><td><button class="admin-action-btn admin-edit" onclick="adminAdjustPoints(${u.id})">调整积分</button><button class="admin-action-btn ${u.is_admin?'admin-delete':'admin-edit'}" onclick="adminToggleAdmin(${u.id},${!u.is_admin})">${u.is_admin?'取消管理员':'设为管理员'}</button></td></tr>`).join('')}</tbody></table>`;
        } catch(e) { c.innerHTML=`<div class="empty-state">${e.message}</div>`; }
    } else if(adminTab==='broadcast') {
        c.innerHTML = `<h2 style="margin-bottom:16px">消息广播</h2><div class="detail-container">
            <div class="form-group"><label class="form-label">消息类型</label><select class="form-select" id="bc-type"><option value="promotion">优惠活动</option><option value="system">系统通知</option></select></div>
            <div class="form-group"><label class="form-label">标题</label><input class="form-input" id="bc-title" placeholder="消息标题"></div>
            <div class="form-group"><label class="form-label">内容</label><textarea class="form-textarea" id="bc-content" placeholder="消息详细内容" style="min-height:120px"></textarea></div>
            <button class="btn btn-primary" onclick="adminBroadcast()">📢 发送给所有用户</button>
        </div>`;
    }
}

async function adminContentList(category) {
    try {
        const data = await apiGet(`/api/admin/content/${category}`);
        const c = document.getElementById('admin-content-list');
        c.innerHTML = `<h3 style="margin:16px 0">${category} (${data.items.length}条)</h3><button class="btn btn-primary" style="margin-bottom:12px" onclick="adminEditContent('${category}',null)">+ 新增</button><table class="admin-table"><thead><tr><th>ID</th><th>名称/标题</th><th>操作</th></tr></thead><tbody>${data.items.map(item=>`<tr><td>${item.id}</td><td>${item.name||item.title||item.season||''}</td><td><button class="admin-action-btn admin-edit" onclick='adminEditContent("${category}","${item.id}")'>编辑</button><button class="admin-action-btn admin-delete" onclick='adminDeleteContent("${category}","${item.id}")'>删除</button></td></tr>`).join('')}</tbody></table>`;
    } catch(e) { showToast(e.message); }
}
async function adminEditContent(category, id) {
    let item = {id:'',name:'',content:''};
    if(id) { try { item = await apiGet(`/api/admin/content/${category}/${id}`); } catch(e) { showToast(e.message); return; } }
    const json = JSON.stringify(item, null, 2);
    const overlay = document.createElement('div');
    overlay.className = 'modal-overlay';
    overlay.id = 'content-edit-modal';
    overlay.innerHTML = `<div class="modal" style="max-width:600px"><button class="modal-close" onclick="document.getElementById('content-edit-modal').remove()">×</button><div class="modal-title">编辑内容 (JSON)</div><textarea class="form-textarea" id="content-json" style="min-height:300px;font-family:monospace;font-size:12px">${json}</textarea><div style="margin-top:12px;display:flex;gap:8px"><button class="btn btn-primary" onclick="adminSaveContent('${category}','${id||''}')">保存</button><button class="btn btn-outline" onclick="document.getElementById('content-edit-modal').remove()">取消</button></div></div>`;
    document.body.appendChild(overlay);
}
async function adminSaveContent(category, id) {
    try {
        const data = JSON.parse(document.getElementById('content-json').value);
        if(id) await apiPut(`/api/admin/content/${category}/${id}`,{data});
        else await apiPost(`/api/admin/content/${category}`,{data});
        showToast('保存成功');
        document.getElementById('content-edit-modal').remove();
        adminContentList(category);
    } catch(e) { showToast('保存失败：'+e.message); }
}
async function adminDeleteContent(category, id) {
    if(!confirm('确认删除？')) return;
    try { await apiDel(`/api/admin/content/${category}/${id}`); showToast('删除成功'); adminContentList(category); } catch(e) { showToast(e.message); }
}
async function adminEditProduct(id) {
    let p = {name:'',category:'食材',description:'',price:0,original_price:0,unit:'份',stock:999,is_active:true};
    if(id) { try { const data = await apiGet(`/api/shop/products/${id}`); p = data; } catch(e) { showToast(e.message); return; } }
    const overlay = document.createElement('div');
    overlay.className = 'modal-overlay'; overlay.id = 'product-edit-modal';
    overlay.innerHTML = `<div class="modal" style="max-width:500px"><button class="modal-close" onclick="document.getElementById('product-edit-modal').remove()">×</button><div class="modal-title">${id?'编辑':'新增'}商品</div>
        <div class="form-group"><label class="form-label">名称</label><input class="form-input" id="pe-name" value="${p.name}"></div>
        <div class="form-group"><label class="form-label">分类</label><input class="form-input" id="pe-category" value="${p.category}"></div>
        <div class="form-group"><label class="form-label">描述</label><textarea class="form-textarea" id="pe-desc">${p.description||''}</textarea></div>
        <div class="form-group"><label class="form-label">价格</label><input class="form-input" type="number" step="0.01" id="pe-price" value="${p.price}"></div>
        <div class="form-group"><label class="form-label">原价</label><input class="form-input" type="number" step="0.01" id="pe-oprice" value="${p.original_price||0}"></div>
        <div class="form-group"><label class="form-label">单位</label><input class="form-input" id="pe-unit" value="${p.unit}"></div>
        <div class="form-group"><label class="form-label">库存</label><input class="form-input" type="number" id="pe-stock" value="${p.stock}"></div>
        <div style="display:flex;gap:8px"><button class="btn btn-primary" onclick="adminSaveProduct(${id||0})">保存</button><button class="btn btn-outline" onclick="document.getElementById('product-edit-modal').remove()">取消</button></div></div>`;
    document.body.appendChild(overlay);
}
async function adminSaveProduct(id) {
    const data = {name:document.getElementById('pe-name').value,category:document.getElementById('pe-category').value,description:document.getElementById('pe-desc').value,price:parseFloat(document.getElementById('pe-price').value),original_price:parseFloat(document.getElementById('pe-oprice').value),unit:document.getElementById('pe-unit').value,stock:parseInt(document.getElementById('pe-stock').value),is_active:true};
    try { if(id) await apiPut(`/api/admin/products/${id}`,data); else await apiPost('/api/admin/products',data); showToast('保存成功'); document.getElementById('product-edit-modal').remove(); renderAdminTab(); } catch(e) { showToast(e.message); }
}
async function adminDeleteProduct(id) { if(!confirm('确认删除？'))return; try{await apiDel(`/api/admin/products/${id}`);showToast('已下架');renderAdminTab();}catch(e){showToast(e.message);} }
async function adminEditBundle(id) {
    let b = {name:'',description:'',price:0,original_price:0,stock:999,items:[],related_recipe_id:'',is_active:true};
    if(id) { try { b = await apiGet(`/api/shop/bundles/${id}`); } catch(e) { showToast(e.message); return; } }
    const overlay = document.createElement('div');
    overlay.className = 'modal-overlay'; overlay.id = 'bundle-edit-modal';
    overlay.innerHTML = `<div class="modal" style="max-width:500px"><button class="modal-close" onclick="document.getElementById('bundle-edit-modal').remove()">×</button><div class="modal-title">${id?'编辑':'新增'}套装</div>
        <div class="form-group"><label class="form-label">名称</label><input class="form-input" id="be-name" value="${b.name}"></div>
        <div class="form-group"><label class="form-label">描述</label><textarea class="form-textarea" id="be-desc">${b.description||''}</textarea></div>
        <div class="form-group"><label class="form-label">价格</label><input class="form-input" type="number" step="0.01" id="be-price" value="${b.price}"></div>
        <div class="form-group"><label class="form-label">套装包含（JSON数组）</label><textarea class="form-textarea" id="be-items" style="font-family:monospace;font-size:11px">${JSON.stringify(b.items||[],null,2)}</textarea></div>
        <div style="display:flex;gap:8px"><button class="btn btn-primary" onclick="adminSaveBundle(${id||0})">保存</button><button class="btn btn-outline" onclick="document.getElementById('bundle-edit-modal').remove()">取消</button></div></div>`;
    document.body.appendChild(overlay);
}
async function adminSaveBundle(id) {
    let items = []; try { items = JSON.parse(document.getElementById('be-items').value); } catch(e) { showToast('套装包含格式错误'); return; }
    const data = {name:document.getElementById('be-name').value,description:document.getElementById('be-desc').value,price:parseFloat(document.getElementById('be-price').value),original_price:0,stock:999,items,is_active:true};
    try { if(id) await apiPut(`/api/admin/bundles/${id}`,data); else await apiPost('/api/admin/bundles',data); showToast('保存成功'); document.getElementById('bundle-edit-modal').remove(); renderAdminTab(); } catch(e) { showToast(e.message); }
}
async function adminDeleteBundle(id) { if(!confirm('确认删除？'))return; try{await apiDel(`/api/admin/bundles/${id}`);showToast('已下架');renderAdminTab();}catch(e){showToast(e.message);} }
async function adminUpdateOrderStatus(id, status) { if(!status)return; try{await apiPut(`/api/admin/orders/${id}/status`,{status});showToast('状态已更新');renderAdminTab();}catch(e){showToast(e.message);} }
async function adminAdjustPoints(id) {
    const points = prompt('输入积分变动值（正数增加，负数减少）：');
    if(points===null) return;
    const desc = prompt('输入说明：') || '管理员调整';
    try { await apiPost(`/api/admin/users/${id}/points`,{points:parseInt(points),description:desc}); showToast('积分已调整'); renderAdminTab(); } catch(e) { showToast(e.message); }
}
async function adminToggleAdmin(id, isAdmin) { if(!confirm(isAdmin?'确认设为管理员？':'确认取消管理员？'))return; try{await apiPut(`/api/admin/users/${id}/admin`,{is_admin:isAdmin});showToast('操作成功');renderAdminTab();}catch(e){showToast(e.message);} }
async function adminOrderManage(id) {
    try {
        const o = await apiGet(`/api/orders/${id}`);
        const overlay = document.createElement('div');
        overlay.className = 'modal-overlay';
        overlay.id = 'order-manage-modal';
        overlay.innerHTML = `<div class="modal" style="max-width:560px">
            <button class="modal-close" onclick="document.getElementById('order-manage-modal').remove()">×</button>
            <div class="modal-title">订单管理 #${o.id} (${o.order_no})</div>
            <div style="margin-bottom:12px;padding:10px;background:var(--bg);border-radius:8px;font-size:13px">
                <div>用户ID: ${o.user_id} | 金额: ¥${o.total_amount} | 状态: <span class="status-badge status-${o.status}">${o.status}</span></div>
                <div style="margin-top:4px">收货: ${o.shipping_name} ${o.shipping_phone} | ${o.shipping_address}</div>
            </div>
            <div class="form-group"><label class="form-label">物流公司</label><input class="form-input" id="om-company" value="${o.shipping_company||''}" placeholder="如：顺丰速运"></div>
            <div class="form-group"><label class="form-label">运单号</label><input class="form-input" id="om-tracking" value="${o.tracking_number||''}" placeholder="物流单号"></div>
            <div class="form-group"><label class="form-label">订单状态</label><select class="form-select" id="om-status"><option value="">不修改</option><option value="pending">待支付</option><option value="paid">已支付</option><option value="shipped">已发货</option><option value="completed">已完成</option><option value="cancelled">已取消</option></select></div>
            <div class="form-group"><label class="form-label">商家备注（用户可见）</label><textarea class="form-textarea" id="om-note" style="min-height:60px" placeholder="给用户的备注信息">${o.admin_note||''}</textarea></div>
            <div style="display:flex;gap:8px;margin-bottom:16px">
                <button class="btn btn-primary" style="flex:1" onclick="adminSaveShipping(${id})">保存物流信息</button>
            </div>
            <hr style="border:none;border-top:1px solid var(--border);margin:12px 0">
            <div class="form-group"><label class="form-label">给用户发送消息</label><input class="form-input" id="om-msg-title" placeholder="消息标题"><textarea class="form-textarea" id="om-msg-content" style="min-height:60px;margin-top:8px" placeholder="消息内容"></textarea></div>
            <button class="btn btn-secondary" style="width:100%" onclick="adminSendOrderMsg(${id})">发送消息给用户</button>
        </div>`;
        document.body.appendChild(overlay);
    } catch(e) { showToast(e.message); }
}
async function adminSaveShipping(id) {
    const payload = {
        shipping_company: document.getElementById('om-company').value,
        tracking_number: document.getElementById('om-tracking').value,
        admin_note: document.getElementById('om-note').value,
    };
    const status = document.getElementById('om-status').value;
    if(status) payload.status = status;
    try { await apiPut(`/api/admin/orders/${id}/shipping`, payload); showToast('物流信息已保存'); document.getElementById('order-manage-modal').remove(); renderAdminTab(); } catch(e) { showToast(e.message); }
}
async function adminSendOrderMsg(id) {
    const title = document.getElementById('om-msg-title').value;
    const content = document.getElementById('om-msg-content').value;
    if(!title||!content) { showToast('请填写标题和内容'); return; }
    try { await apiPost(`/api/admin/orders/${id}/message`, {title, content}); showToast('消息已发送'); document.getElementById('om-msg-title').value=''; document.getElementById('om-msg-content').value=''; } catch(e) { showToast(e.message); }
}
async function adminBroadcast() {
    const type = document.getElementById('bc-type').value;
    const title = document.getElementById('bc-title').value;
    const content = document.getElementById('bc-content').value;
    if(!title||!content) { showToast('请填写标题和内容'); return; }
    try { const r = await apiPost('/api/admin/broadcast', {type, title, content}); showToast(`广播成功，已发送给 ${r.sent} 位用户`); document.getElementById('bc-title').value=''; document.getElementById('bc-content').value=''; } catch(e) { showToast(e.message); }
}

// ==================== Toast ====================
function showToast(msg) {
    let t = document.getElementById('toast');
    if(!t) { t = document.createElement('div'); t.id='toast'; t.className='toast'; document.body.appendChild(t); }
    t.textContent = msg; t.classList.add('show');
    setTimeout(()=>t.classList.remove('show'), 2500);
}

// ==================== 消息通知 ====================
async function renderMessages() {
    if(!requireLogin()) return;
    const main = document.getElementById('main-content');
    main.innerHTML = `<h1 class="page-title">消息通知</h1><div id="msg-content"><div class="loading"><div class="loading-spinner"></div>加载中...</div></div>`;
    try {
        const data = await apiGet('/api/messages');
        const msgs = data.messages;
        if(!msgs.length) {
            document.getElementById('msg-content').innerHTML = `<div class="empty-state"><div class="empty-icon">🔔</div><p>暂无消息</p></div>`;
            return;
        }
        const typeIcon = {promotion:'🎉', order:'📦', system:'📢'};
        const typeName = {promotion:'优惠活动', order:'订单通知', system:'系统通知'};
        document.getElementById('msg-content').innerHTML = `
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px">
                <span style="color:var(--text-light)">共 ${msgs.length} 条消息，${data.unread_count} 条未读</span>
                <button class="btn btn-secondary" onclick="markAllRead()">全部已读</button>
            </div>
            <div class="cart-list">${msgs.map(m=>`
                <div class="cart-item-row" style="${!m.is_read?'background:#f0f9f4':''};cursor:pointer" onclick="openMessage(${m.id}, ${m.related_order_id||'null'})">
                    <div style="font-size:24px;margin-right:12px">${typeIcon[m.type]||'📢'}</div>
                    <div style="flex:1">
                        <div style="display:flex;justify-content:space-between;align-items:center">
                            <span style="font-weight:600">${m.title}</span>
                            <span style="font-size:12px;color:var(--text-light)">${typeName[m.type]||m.type}</span>
                        </div>
                        <div style="font-size:13px;color:var(--text-light);margin-top:4px">${m.content.substring(0,60)}${m.content.length>60?'...':''}</div>
                        <div style="font-size:11px;color:var(--text-light);margin-top:4px">${m.created_at?.substring(0,16)||''} ${!m.is_read?'<span style="color:#e74c3c;margin-left:8px">● 未读</span>':''}</div>
                    </div>
                </div>`).join('')}</div>`;
        unreadCount = data.unread_count;
        updateHeader();
    } catch(e) { document.getElementById('msg-content').innerHTML = `<div class="empty-state">${e.message}</div>`; }
}
async function markAllRead() {
    try { await apiPut('/api/messages/read-all'); showToast('已全部标记为已读'); renderMessages(); } catch(e) { showToast(e.message); }
}
async function openMessage(id, orderId) {
    try { await apiPut(`/api/messages/${id}/read`); } catch(e) {}
    if(orderId) navigate('order-detail', {id: orderId});
    else { refreshUnreadCount(); renderMessages(); }
}

// ==================== 个人Profile与注册引导 ====================
let quickQuizAnswers = {};
let quickQuizQuestions = [];

async function saveProfile() {
    const birthday = document.getElementById('pf-birthday')?.value;
    const gender = document.getElementById('pf-gender')?.value;
    const region = document.getElementById('pf-region')?.value;
    const constitution = document.getElementById('pf-constitution')?.value;
    if(!birthday || !gender || !region || !constitution) {
        showToast('请填写全部信息'); return;
    }
    try {
        const r = await apiPut('/api/user/profile', {birthday, gender, region, constitution_type: constitution});
        currentUser = r.user;
        showToast(r.profile_completed ? '档案已完善，推荐将更精准！' : '已保存');
        if(userTab==='profile') renderUserTab();
    } catch(e) { showToast(e.message); }
}

async function startQuickConstitution() {
    try {
        const data = await apiGet('/api/constitution/quick-questions');
        quickQuizQuestions = data.questions;
        quickQuizAnswers = {};
        showQuickQuizModal(0);
    } catch(e) { showToast(e.message); }
}

function showQuickQuizModal(index) {
    const existing = document.getElementById('quiz-modal');
    if(existing) existing.remove();
    const q = quickQuizQuestions[index];
    const overlay = document.createElement('div');
    overlay.className = 'modal-overlay';
    overlay.id = 'quiz-modal';
    overlay.innerHTML = `<div class="modal" style="max-width:480px">
        <div class="modal-title">体质快速测评 (${index+1}/${quickQuizQuestions.length})</div>
        <div style="font-size:16px;margin:20px 0;line-height:1.6">${q.question}</div>
        <div style="display:flex;gap:12px;margin-bottom:16px">
            <button class="btn btn-primary" style="flex:1" onclick="answerQuickQuiz(${index},'yes')">是</button>
            <button class="btn btn-secondary" style="flex:1" onclick="answerQuickQuiz(${index},'no')">否</button>
        </div>
        <div style="height:6px;background:var(--bg);border-radius:3px;overflow:hidden">
            <div style="height:100%;width:${((index)/quickQuizQuestions.length)*100}%;background:var(--primary);transition:width 0.3s"></div>
        </div></div>`;
    document.body.appendChild(overlay);
}

async function answerQuickQuiz(index, answer) {
    const q = quickQuizQuestions[index];
    quickQuizAnswers[q.id] = answer;
    if(index < quickQuizQuestions.length - 1) {
        showQuickQuizModal(index + 1);
    } else {
        // 提交测评
        try {
            const r = await apiPost('/api/constitution/quick-assess', quickQuizAnswers);
            document.getElementById('quiz-modal')?.remove();
            const constInput = document.getElementById('pf-constitution');
            if(constInput) constInput.value = r.constitution_type;
            showToast(`测评结果：${r.constitution_type}`);
            // 如果是注册引导流程，继续下一步
            if(window._profileCompletionFlow) {
                window._profileCompletionFlow.constitution = r.constitution_type;
                completeProfileRegistration();
            }
        } catch(e) { showToast(e.message); }
    }
}

// 注册后Profile完善引导
let profileFlowData = {};

function showProfileCompletion() {
    window._profileCompletionFlow = true;
    profileFlowData = {};
    const overlay = document.createElement('div');
    overlay.className = 'modal-overlay';
    overlay.id = 'profile-setup-modal';
    overlay.innerHTML = `<div class="modal" style="max-width:520px">
        <div class="modal-title">完善个人健康档案</div>
        <p style="color:var(--text-light);margin-bottom:20px">填写基本信息并完成体质测评，系统将为您提供个性化健康推荐</p>
        <div class="form-group"><label class="form-label">出生日期</label><input type="date" class="form-input" id="ps-birthday"></div>
        <div class="form-group"><label class="form-label">性别</label>
            <select class="form-input" id="ps-gender"><option value="">请选择</option><option value="male">男</option><option value="female">女</option></select></div>
        <div class="form-group"><label class="form-label">长期居住地</label>
            <select class="form-input" id="ps-region"><option value="">请选择</option>
            ${['华北','东北','华东','华中','华南','西南','西北','港澳台'].map(r=>`<option value="${r}">${r}</option>`).join('')}
            </select></div>
        <button class="btn btn-primary" style="width:100%" onclick="submitProfileBasic()">下一步：体质测评</button>
        <button class="btn btn-secondary" style="width:100%;margin-top:8px" onclick="skipProfileSetup()">稍后再说</button>
    </div>`;
    document.body.appendChild(overlay);
}

async function submitProfileBasic() {
    const birthday = document.getElementById('ps-birthday').value;
    const gender = document.getElementById('ps-gender').value;
    const region = document.getElementById('ps-region').value;
    if(!birthday || !gender || !region) { showToast('请填写全部信息'); return; }
    profileFlowData = {birthday, gender, region};
    document.getElementById('profile-setup-modal')?.remove();
    // 先保存基本信息
    try {
        await apiPut('/api/user/profile', {birthday, gender, region});
    } catch(e) {}
    // 启动体质测评
    startQuickConstitution();
}

async function completeProfileRegistration() {
    try {
        await apiPut('/api/user/profile', {
            birthday: profileFlowData.birthday,
            gender: profileFlowData.gender,
            region: profileFlowData.region,
            constitution_type: profileFlowData.constitution,
        });
        // 刷新用户信息
        await checkAuth();
        updateHeader();
        showToast('档案完善成功！开始您的健康之旅吧');
        window._profileCompletionFlow = false;
    } catch(e) { showToast(e.message); }
}

function skipProfileSetup() {
    document.getElementById('profile-setup-modal')?.remove();
    window._profileCompletionFlow = false;
    showToast('可在用户中心随时完善档案');
}

// ==================== 初始化 ====================
async function init() {
    // 构建头部
    const headerInner = document.querySelector('.header-inner');
    if(headerInner && !document.querySelector('.header-right')) {
        const right = document.createElement('div');
        right.className = 'header-right';
        headerInner.appendChild(right);
    }
    updateHeader();
    await checkAuth();
    updateHeader();
    if(currentUser) { refreshCartCount(); refreshUnreadCount(); }
    // 已登录但Profile未完成时引导完善
    if(currentUser && !currentUser.profile_completed) {
        setTimeout(showProfileCompletion, 1000);
    }
    navigate('today');
}

document.addEventListener('DOMContentLoaded', init);
