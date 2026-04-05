/**
 * history.js — Страница истории оптимизаций. AssetAlpha v3.0
 *
 * Авторизованные: GET /api/history + DELETE /api/history/{id}  (PostgreSQL)
 * Гости v3.0:     GET/POST/DELETE /api/guest/history            (in-memory, cookie-сессия)
 *
 * Изменения v3.0:
 * - GuestHistory переключён с localStorage на бэкенд /api/guest/*
 * - Данные гостя хранятся в памяти сервера, не в БД
 * - При logout гостя вызывается POST /api/guest/clear → cookie удаляется
 * - localStorage как fallback если бэкенд недоступен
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


// ── Утилиты хеширования гостевых записей ─────────────────────────

/**
 * djb2 hash — быстрый некриптографический хеш строки.
 * Возвращает 8-символьную hex-строку.
 */
function _djb2Hash(str) {
    let h = 5381;
    for (let i = 0; i < str.length; i++) {
        h = ((h << 5) + h) ^ str.charCodeAt(i);
        h >>>= 0;
    }
    return h.toString(16).padStart(8, '0');
}

/**
 * Генерирует session_hash из ключевых полей записи.
 * bucket = YYYY-MM-DDThh (точность до часа).
 */
function _entryHash(entry) {
    const tickers = (entry.tickers || []).slice().sort().join(',');
    const model   = entry.model || '';
    const bucket  = (entry.created_at || new Date().toISOString()).slice(0, 13);
    return _djb2Hash(tickers + '|' + model + '|' + bucket);
}

// ── Гостевая история (бэкенд /api/guest/*, v3.0) ─────────────────────────────

const GuestHistory = {
    /**
     * Инициализация гостевой сессии на сервере.
     * Вызывать при первом обращении к истории гостя.
     */
    async ensureSession() {
        try {
            await fetch('/api/guest/session', { method: 'POST', credentials: 'include' });
        } catch (e) {
            console.warn('[GuestHistory] Не удалось создать сессию:', e);
        }
    },

    /**
     * Получить все записи истории гостя с сервера.
     * Fallback: localStorage если бэкенд недоступен.
     */
    async getAll() {
        try {
            const resp = await fetch('/api/guest/history', { credentials: 'include' });
            if (resp.ok) return await resp.json();
        } catch (e) {
            console.warn('[GuestHistory] Fallback на localStorage:', e);
        }
        // Fallback: читаем из localStorage (legacy v2.7)
        try { return JSON.parse(localStorage.getItem('aa_guest_history') || '[]'); }
        catch { return []; }
    },

    /**
     * Добавить запись. Отправляет POST на /api/guest/history.
     */
    async add(entry) {
        try {
            const resp = await fetch('/api/guest/history', {
                method: 'POST',
                credentials: 'include',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(entry),
            });
            if (resp.ok) {
                const data = await resp.json();
                return data.id;
            }
        } catch (e) {
            console.warn('[GuestHistory] add fallback:', e);
        }
        // Fallback: localStorage
        const rows = JSON.parse(localStorage.getItem('aa_guest_history') || '[]');
        const id = Date.now();
        rows.unshift({ id, ...entry, created_at: new Date().toISOString() });
        localStorage.setItem('aa_guest_history', JSON.stringify(rows.slice(0, 50)));
        return id;
    },

    /**
     * Удалить запись по id.
     */
    async delete(id) {
        try {
            await fetch(`/api/guest/history/${id}`, {
                method: 'DELETE',
                credentials: 'include',
            });
        } catch (e) {
            // Fallback: localStorage
            const rows = JSON.parse(localStorage.getItem('aa_guest_history') || '[]')
                .filter(r => r.id !== id);
            localStorage.setItem('aa_guest_history', JSON.stringify(rows));
        }
    },

    /**
     * Очистить всю историю и завершить сессию.
     * Вызывается при logout гостя.
     */
    async clear() {
        try {
            await fetch('/api/guest/clear', { method: 'POST', credentials: 'include' });
        } catch (e) {
            console.warn('[GuestHistory] clear error:', e);
        }
        // Чистим localStorage тоже (legacy)
        localStorage.removeItem('aa_guest_history');
    },

    /**
     * Найти запись по id (для detail-раскрытия).
     */
    async getById(id) {
        const all = await this.getAll();
        return all.find(r => r.id === id) || null;
    },
};

// Экспортируем для использования в dashboard.js при сохранении результата
window.GuestHistory = GuestHistory;

document.addEventListener('DOMContentLoaded', () => {
    loadHistory();
    document.getElementById('refreshHistoryBtn')?.addEventListener('click', loadHistory);
});

// Re-render when language changes so all t() calls pick up the new locale
document.addEventListener('aa:languageChanged', () => {
    loadHistory();
});


// ── Загрузка ──────────────────────────────────────────────────────

async function loadHistory() {
    const content = document.getElementById('historyContent');
    const countEl = document.getElementById('historyCount');
    if (!content) return;

    const token = typeof Auth !== 'undefined' ? Auth.getToken() : null;

    if (!token) {
        // Гостевой режим — читаем из бэкенд-сессии (v3.0)
        await GuestHistory.ensureSession();
        const rows = await GuestHistory.getAll();
        if (countEl) countEl.textContent = rows.length ? `${rows.length} ${t('hist.recordsSession')}` : '—';

        if (!rows.length) {
            content.innerHTML = `
                <div class="history-empty">
                    <div class="history-empty-icon">📭</div>
                    <div class="history-empty-text">${t('hist.empty')}</div>
                    <p style="font-size:12px;color:var(--text-muted);margin-top:8px;">
                        ${t('hist.sessionNote')} 
                        <a href="login.html" style="color:var(--accent);">${t('hist.login')}</a> ${t('hist.loginNote')}
                    </p>
                </div>`;
            return;
        }

        renderTable(rows, content, true);
        return;
    }

    content.innerHTML = `<div class="history-empty"><div class="history-empty-icon">⏳</div><div class="history-empty-text">${t('common.loading')}</div></div>`;

    try {
        const rows = await apiRequest('/api/history');
        if (countEl) countEl.textContent = `${rows.length} ${t('hist.records')}`;
        renderTable(rows, content, false);
    } catch(err) {
        content.innerHTML = `<div class="history-empty"><div class="history-empty-icon">❌</div><div class="history-empty-text">${t('hist.loadError')}: ${err.message}</div></div>`;
    }
}


// ── Рендер таблицы ────────────────────────────────────────────────

function renderTable(rows, container, isGuest) {
    if (!rows.length) {
        container.innerHTML = `
            <div class="history-empty">
                <div class="history-empty-icon">📭</div>
                <div class="history-empty-text">${t('hist.empty')}</div>
            </div>`;
        return;
    }

    const tbody = rows.map(r => renderRow(r)).join('');

    container.innerHTML = `
        ${isGuest ? `<div style="font-size:12px;color:var(--text-muted);padding:8px 16px;border-bottom:1px solid var(--border);">
            📋 ${t('hist.sessionLocal')} <a href="login.html" style="color:var(--accent);">${t('hist.login')}</a> ${t('hist.persistNote')}
        </div>` : ''}
        <div class="history-table-wrap">
            <table class="history-table">
                <thead>
                    <tr>
                        <th>#</th>
                        <th>${t('hist.date')}</th>
                        <th>${t('hist.tickers')}</th>
                        <th>${t('hist.model')}</th>
                        <th>Sharpe</th>
                        <th>${t('hist.return')}</th>
                        <th>${t('hist.volatility')}</th>
                        <th></th>
                    </tr>
                </thead>
                <tbody id="historyTbody" data-guest="${isGuest ? '1' : '0'}">
                    ${tbody}
                </tbody>
            </table>
        </div>`;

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
        <td style="white-space:nowrap;color:var(--text-muted);font-size:12px;"
            data-date-iso="${r.created_at || ''}"
            data-date-time="true">${date}</td>
        <td><div class="tickers-list">${tickers}</div></td>
        <td><span class="model-badge">${escH(model)}</span></td>
        <td><span class="metric-val ${sharpeClass}">${sharpe}</span></td>
        <td><span class="metric-val">${ret}</span></td>
        <td><span class="metric-val">${vol}</span></td>
        <td>
            <button class="hist-del-btn" data-id="${r.id}" data-action="delete" title="${t('tbl.delete')}">✕</button>
        </td>
    </tr>`;
}

function renderDetailRow(detail, afterId) {
    const m = detail.result_json;
    const metrics = [
        { label: t('modal.sharpe'),   value: detail.sharpe != null ? detail.sharpe.toFixed(3) : '—' },
        { label: t('hist.annualReturn'), value: detail.expected_return != null ? detail.expected_return.toFixed(2) + '%' : '—' },
        { label: t('hist.volatility'),  value: detail.expected_volatility != null ? detail.expected_volatility.toFixed(2) + '%' : '—' },
        { label: t('res.budget'),         value: detail.budget != null ? '$' + Math.round(detail.budget).toLocaleString() : '—' },
        { label: t('hist.bestModel'),  value: MODEL_LABELS[detail.best_portfolio] || detail.best_portfolio || '—' },
        { label: t('hist.tickerCount'),        value: (detail.tickers || []).length },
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
                <div style="font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.06em;color:var(--text-muted);margin-bottom:10px;">${t('hist.optimalWeights')}</div>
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
    const isGuest = tbody?.dataset.guest === '1';
    const existingDetail = tbody?.querySelector(`[data-detail-for="${id}"]`);

    if (existingDetail) {
        existingDetail.remove();
        row.classList.remove('expanded');
        delete _expanded[id];
        return;
    }

    row.classList.add('expanded');
    _expanded[id] = true;

    const placeholder = document.createElement('tr');
    placeholder.className = 'history-detail-row';
    placeholder.dataset.detailFor = id;
    placeholder.innerHTML = `<td colspan="8" style="padding:16px 20px;color:var(--text-muted);font-style:italic;">${t('hist.loadingDetails')}</td>`;
    row.insertAdjacentElement('afterend', placeholder);

    try {
        let detail;
        if (isGuest) {
            detail = await GuestHistory.getById(id);
            if (!detail) throw new Error(t('hist.notFound'));
        } else {
            detail = await apiRequest(`/api/history/${id}`);
        }
        placeholder.outerHTML = renderDetailRow(detail, id);
    } catch(err) {
        placeholder.innerHTML = `<td colspan="8" style="padding:16px 20px;color:#f87171;">${t('common.error')}: ${err.message}</td>`;
    }
}

async function deleteEntry(id) {
    const ok = await showConfirm(t('hist.confirmDelete'));
    if (!ok) return;

    const tbody = document.getElementById('historyTbody');
    const isGuest = tbody?.dataset.guest === '1';

    try {
        if (isGuest) {
            await GuestHistory.delete(id);
        } else {
            await apiRequest(`/api/history/${id}`, 'DELETE');
        }
        showToast(t('hist.deleted'), 'success');
        loadHistory();
    } catch(err) {
        showToast(t('hist.deleteError') + ': ' + err.message, 'error');
    }
}


// ── Утилиты ───────────────────────────────────────────────────────

function formatDate(isoStr) {
    if (!isoStr) return '—';
    // Делегируем в AppState — там учитывается формат из настроек
    if (typeof AppState !== 'undefined') {
        return AppState.formatDate(isoStr, true);
    }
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
