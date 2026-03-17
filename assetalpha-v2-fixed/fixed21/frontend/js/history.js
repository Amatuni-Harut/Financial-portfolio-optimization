/**
 * history.js — Страница истории оптимизаций. AssetAlpha v1.4
 *
 * Загружает список из GET /api/history.
 * Клик по строке — раскрывает детали.
 * Кнопка ✕ — удаляет запись через DELETE /api/history/{id}.
 */

const MODEL_LABELS = {
    max_sharpe:     'Max Sharpe',
    min_volatility: 'Min Volatility',
    risk_parity:    'Risk Parity',
    min_cvar:       'Min CVaR',
    monte_carlo:    'Monte Carlo',
    equal_weight:   'Equal Weight',
    all:            'All Models',
};

// Строка уже раскрыта? id → true
const _expanded = {};

document.addEventListener('DOMContentLoaded', () => {
    loadHistory();

    document.getElementById('refreshHistoryBtn')?.addEventListener('click', loadHistory);
});


// ── Загрузка ──────────────────────────────────────────────────────

async function loadHistory() {
    const content = document.getElementById('historyContent');
    const countEl = document.getElementById('historyCount');
    if (!content) return;

    // Проверяем авторизацию
    const token = typeof Auth !== 'undefined' ? Auth.getToken() : null;
    if (!token) {
        content.innerHTML = `
            <div class="history-auth-msg">
                <div style="font-size:40px;margin-bottom:12px;">🔒</div>
                <p>Войдите в аккаунт, чтобы видеть историю оптимизаций</p>
                <a href="login.html" class="btn btn-primary" style="display:inline-block;padding:10px 28px;">Войти</a>
            </div>`;
        if (countEl) countEl.textContent = '—';
        return;
    }

    content.innerHTML = '<div class="history-empty"><div class="history-empty-icon">⏳</div><div class="history-empty-text">Загрузка...</div></div>';

    try {
        const rows = await apiRequest('/api/history');
        if (countEl) countEl.textContent = `${rows.length} записей`;
        renderTable(rows, content);
    } catch(err) {
        content.innerHTML = `<div class="history-empty"><div class="history-empty-icon">❌</div><div class="history-empty-text">Ошибка загрузки: ${err.message}</div></div>`;
    }
}


// ── Рендер таблицы ────────────────────────────────────────────────

function renderTable(rows, container) {
    if (!rows.length) {
        container.innerHTML = `
            <div class="history-empty">
                <div class="history-empty-icon">📭</div>
                <div class="history-empty-text">История пуста — запустите первую оптимизацию</div>
            </div>`;
        return;
    }

    const tbody = rows.map(r => renderRow(r)).join('');

    container.innerHTML = `
        <div class="history-table-wrap">
            <table class="history-table">
                <thead>
                    <tr>
                        <th>#</th>
                        <th>Дата</th>
                        <th>Тикеры</th>
                        <th>Модель</th>
                        <th>Sharpe</th>
                        <th>Доходность</th>
                        <th>Волатильность</th>
                        <th></th>
                    </tr>
                </thead>
                <tbody id="historyTbody">
                    ${tbody}
                </tbody>
            </table>
        </div>`;

    // Event delegation
    document.getElementById('historyTbody')?.addEventListener('click', handleTableClick);
}

function renderRow(r) {
    const date   = formatDate(r.created_at);
    const sharpe = r.sharpe != null ? r.sharpe.toFixed(2) : '—';
    const ret    = r.expected_return != null ? r.expected_return.toFixed(1) + '%' : '—';
    const vol    = r.expected_volatility != null ? r.expected_volatility.toFixed(1) + '%' : '—';
    const model  = MODEL_LABELS[r.model] || r.model;

    const tickers = (r.tickers || []).slice(0, 6).map(t =>
        `<span class="ticker-chip">${escH(t)}</span>`
    ).join('') + (r.tickers.length > 6 ? `<span class="ticker-chip">+${r.tickers.length - 6}</span>` : '');

    const sharpeClass = r.sharpe != null
        ? (r.sharpe >= 1 ? 'metric-val--good' : r.sharpe < 0.5 ? 'metric-val--bad' : '')
        : '';

    return `
    <tr data-id="${r.id}" data-action="expand">
        <td style="color:var(--text-muted);font-size:12px;">${r.id}</td>
        <td style="white-space:nowrap;color:var(--text-muted);font-size:12px;">${date}</td>
        <td><div class="tickers-list">${tickers}</div></td>
        <td><span class="model-badge">${escH(model)}</span></td>
        <td><span class="metric-val ${sharpeClass}">${sharpe}</span></td>
        <td><span class="metric-val">${ret}</span></td>
        <td><span class="metric-val">${vol}</span></td>
        <td>
            <button class="hist-del-btn" data-id="${r.id}" data-action="delete" title="Удалить">✕</button>
        </td>
    </tr>`;
}

function renderDetailRow(detail, afterId) {
    const m = detail.result_json;
    const metrics = [
        { label: 'Sharpe Ratio',   value: detail.sharpe != null ? detail.sharpe.toFixed(3) : '—' },
        { label: 'Доходность (г)', value: detail.expected_return != null ? detail.expected_return.toFixed(2) + '%' : '—' },
        { label: 'Волатильность',  value: detail.expected_volatility != null ? detail.expected_volatility.toFixed(2) + '%' : '—' },
        { label: 'Бюджет',         value: detail.budget != null ? '$' + Math.round(detail.budget).toLocaleString() : '—' },
        { label: 'Лучшая модель',  value: MODEL_LABELS[detail.best_portfolio] || detail.best_portfolio || '—' },
        { label: 'Тикеров',        value: (detail.tickers || []).length },
    ];
    if (m?.metrics?.sortino_ratio != null) {
        metrics.push({ label: 'Sortino', value: m.metrics.sortino_ratio.toFixed(3) });
    }
    if (m?.metrics?.cvar_95 != null) {
        metrics.push({ label: 'CVaR 95%', value: m.metrics.cvar_95.toFixed(2) + '%' });
    }

    const cards = metrics.map(met => `
        <div class="detail-metric">
            <div class="detail-metric-label">${escH(met.label)}</div>
            <div class="detail-metric-value">${escH(String(met.value))}</div>
        </div>`).join('');

    // Веса лучшего портфеля
    let weightsHtml = '';
    if (m?.optimized_weights) {
        const wEntries = Object.entries(m.optimized_weights)
            .sort((a, b) => b[1] - a[1])
            .slice(0, 10);
        const bars = wEntries.map(([t, w]) => `
            <div style="display:flex;align-items:center;gap:10px;margin-bottom:6px;">
                <span style="width:60px;font-size:12px;font-weight:700;color:var(--accent);">${escH(t)}</span>
                <div style="flex:1;height:8px;background:rgba(255,255,255,0.06);border-radius:4px;overflow:hidden;">
                    <div style="height:100%;width:${(w*100).toFixed(1)}%;background:var(--accent,#a1a364);border-radius:4px;"></div>
                </div>
                <span style="font-size:12px;color:var(--text-muted);width:40px;text-align:right;">${(w*100).toFixed(1)}%</span>
            </div>`).join('');
        weightsHtml = `
            <div style="padding:0 20px 16px;">
                <div style="font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.06em;color:var(--text-muted);margin-bottom:10px;">Оптимальные веса</div>
                ${bars}
            </div>`;
    }

    return `
    <tr class="history-detail-row" data-detail-for="${afterId}">
        <td colspan="8">
            <div class="history-detail-inner">${cards}</div>
            ${weightsHtml}
        </td>
    </tr>`;
}


// ── Обработка кликов ──────────────────────────────────────────────

async function handleTableClick(e) {
    const delBtn = e.target.closest('[data-action="delete"]');
    if (delBtn) {
        e.stopPropagation();
        await deleteEntry(parseInt(delBtn.dataset.id));
        return;
    }

    const row = e.target.closest('[data-action="expand"]');
    if (row) {
        await toggleDetail(row);
    }
}

async function toggleDetail(row) {
    const id = parseInt(row.dataset.id);
    const tbody = document.getElementById('historyTbody');
    const existingDetail = tbody?.querySelector(`[data-detail-for="${id}"]`);

    if (existingDetail) {
        existingDetail.remove();
        row.classList.remove('expanded');
        delete _expanded[id];
        return;
    }

    row.classList.add('expanded');
    _expanded[id] = true;

    // Placeholder
    const placeholder = document.createElement('tr');
    placeholder.className = 'history-detail-row';
    placeholder.dataset.detailFor = id;
    placeholder.innerHTML = `<td colspan="8" style="padding:16px 20px;color:var(--text-muted);font-style:italic;">Загрузка деталей...</td>`;
    row.insertAdjacentElement('afterend', placeholder);

    try {
        const detail = await apiRequest(`/api/history/${id}`);
        placeholder.outerHTML = renderDetailRow(detail, id);
    } catch(err) {
        placeholder.innerHTML = `<td colspan="8" style="padding:16px 20px;color:#f87171;">Ошибка: ${err.message}</td>`;
    }
}

async function deleteEntry(id) {
    const ok = await showConfirm('Удалить эту запись из истории?');
    if (!ok) return;
    try {
        await apiRequest(`/api/history/${id}`, 'DELETE');
        showToast('Запись удалена', 'success');
        loadHistory();
    } catch(err) {
        showToast('Ошибка удаления: ' + err.message, 'error');
    }
}


// ── Утилиты ───────────────────────────────────────────────────────

function formatDate(isoStr) {
    if (!isoStr) return '—';
    try {
        const d = new Date(isoStr);
        return d.toLocaleDateString('ru-RU', { day:'2-digit', month:'2-digit', year:'2-digit' })
             + ' ' + d.toLocaleTimeString('ru-RU', { hour:'2-digit', minute:'2-digit' });
    } catch { return isoStr.slice(0, 16); }
}

function escH(s) {
    return String(s)
        .replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}
