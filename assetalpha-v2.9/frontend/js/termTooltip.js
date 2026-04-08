/**
 * termTooltip.js — Интерактивные термины словаря. AssetAlpha v2.1
 *
 * Работает на всех страницах КРОМЕ glossary.html.
 * При клике на кликабельный термин — всплывающий тултип в нижнем левом углу.
 * Данные берёт из GLOSSARY_TERMS (glossary.js должен быть загружен раньше).
 */

(function () {
    'use strict';

    // Не запускаем на странице словаря
    if (window.location.pathname.includes('glossary')) return;

    // Ждём загрузки DOM и glossary.js
    document.addEventListener('DOMContentLoaded', initTermTooltip);

    // ──────────────────────────────────────────────────────────────────
    // КАРТА ТЕРМИНОВ: все возможные вхождения → id термина
    // ──────────────────────────────────────────────────────────────────

    function buildTermMap() {
        if (typeof GLOSSARY_TERMS === 'undefined') return {};
        const map = {};
        GLOSSARY_TERMS.forEach(term => {
            // Русское название
            if (term.ru) map[term.ru.toLowerCase()] = term.id;
            // Английское название
            if (term.en) map[term.en.toLowerCase()] = term.id;
            // Армянское название
            if (term.hy && typeof term.hy === 'string') map[term.hy.toLowerCase()] = term.id;
            // Теги
            (term.tags || []).forEach(tag => {
                const key = tag.toLowerCase();
                if (key.length >= 3) map[key] = term.id;  // пропускаем слишком короткие
            });
        });
        return map;
    }

    // Сортируем по убыванию длины — жадный матч (длинные первыми)
    function buildSortedPhrases(termMap) {
        return Object.keys(termMap).sort((a, b) => b.length - a.length);
    }

    // ──────────────────────────────────────────────────────────────────
    // ОБХОД DOM: заменяем текстовые узлы
    // ──────────────────────────────────────────────────────────────────

    // Узлы которые не трогаем
    const SKIP_TAGS = new Set([
        'SCRIPT', 'STYLE', 'TEXTAREA', 'INPUT', 'SELECT', 'OPTION',
        'CODE', 'PRE', 'A', 'BUTTON', 'LABEL', 'CANVAS', 'SVG', 'NAV',
        'ASIDE', 'HEADER', 'FOOTER',
    ]);

    // Классы контейнеров которые не трогаем
    const SKIP_CLASSES = [
        'sidebar', 'nav-', 'logo', 'toast', 'modal',
        'term-link',  // уже обработан
    ];
    function shouldSkip(node) {
        if (!node || !node.parentElement) return false;
        const skipClasses = ['v-modal', 'v-modal-overlay', 'term-clickable', 'no-annotate'];

        // Безопасное получение строки классов (работает и для HTML, и для SVG)
        const cls = typeof node.parentElement.className === 'string'
            ? node.parentElement.className
            : node.parentElement.getAttribute('class') || '';

        return skipClasses.some(s => cls.includes(s));
    }

    /**
     * Рекурсивно обходит DOM-дерево и оборачивает вхождения терминов
     * в <span class="term-link" data-term-id="...">
     */
    function annotateNode(node, termMap, sortedPhrases) {
        if (node.nodeType === 3) {
            // Текстовый узел
            const text = node.nodeValue;
            if (!text || !text.trim()) return;

            const lower = text.toLowerCase();
            let matched = null;
            let matchStart = -1;
            let matchPhrase = '';

            for (const phrase of sortedPhrases) {
                const idx = lower.indexOf(phrase);
                if (idx !== -1) {
                    // Проверяем границы слова (не срабатываем внутри слова)
                    const before = idx === 0 ? '' : lower[idx - 1];
                    const after = idx + phrase.length >= lower.length ? '' : lower[idx + phrase.length];
                    const isBoundaryBefore = !before || /[\s(\[,;:"]/.test(before);
                    const isBoundaryAfter = !after || /[\s)\],;:.!?"']/.test(after);
                    if (isBoundaryBefore && isBoundaryAfter) {
                        matched = phrase;
                        matchStart = idx;
                        matchPhrase = phrase;
                        break;
                    }
                }
            }

            if (!matched) return;

            const termId = termMap[matchPhrase];
            const parent = node.parentNode;
            if (!parent || shouldSkip(parent)) return;

            // Не дублируем уже обёрнутые
            if (parent.classList && parent.classList.contains('term-link')) return;

            // Разбиваем: до | совпадение | после
            const before = text.slice(0, matchStart);
            const match = text.slice(matchStart, matchStart + matched.length);
            const after = text.slice(matchStart + matched.length);

            const span = document.createElement('span');
            span.className = 'term-link';
            span.dataset.termId = termId;
            span.textContent = match;
            span.title = 'Термин словаря — нажмите для объяснения';

            const frag = document.createDocumentFragment();
            if (before) frag.appendChild(document.createTextNode(before));
            frag.appendChild(span);
            if (after) frag.appendChild(document.createTextNode(after));

            parent.replaceChild(frag, node);

            // Рекурсивно обрабатываем остаток (after-часть может тоже содержать термин)
            if (after) {
                const newAfterNode = parent.lastChild;
                if (newAfterNode && newAfterNode.nodeType === 3) {
                    annotateNode(newAfterNode, termMap, sortedPhrases);
                }
            }
            return;
        }

        if (node.nodeType === 1) {
            if (shouldSkip(node)) return;
            // Клонируем список дочерних (replaceChild меняет коллекцию)
            const children = Array.from(node.childNodes);
            children.forEach(child => annotateNode(child, termMap, sortedPhrases));
        }
    }

    function annotateContainer(root, termMap, sortedPhrases) {
        if (!root) return;
        Array.from(root.childNodes).forEach(child => annotateNode(child, termMap, sortedPhrases));
    }

    // ──────────────────────────────────────────────────────────────────
    // ТУЛТИП (нижний левый угол)
    // ──────────────────────────────────────────────────────────────────

    let _tooltipEl = null;
    let _hideTimer = null;

    function getTooltip() {
        if (_tooltipEl) return _tooltipEl;

        _tooltipEl = document.createElement('div');
        _tooltipEl.id = 'termTooltip';
        _tooltipEl.style.cssText = `
            position: fixed;
            bottom: 24px;
            left: 24px;
            z-index: 9990;
            max-width: 340px;
            min-width: 220px;
            background: var(--card-bg, #1a1a1a);
            border: 1.5px solid var(--border, rgba(255,255,255,0.12));
            border-radius: 14px;
            box-shadow: 0 8px 40px rgba(0,0,0,0.55);
            padding: 0;
            opacity: 0;
            transform: translateY(10px);
            transition: opacity 0.18s ease, transform 0.18s ease;
            pointer-events: none;
            overflow: hidden;
        `;
        document.body.appendChild(_tooltipEl);
        return _tooltipEl;
    }

    function showTooltip(termId) {
        if (typeof GLOSSARY_TERMS === 'undefined') return;
        const term = GLOSSARY_TERMS.find(t => t.id === termId);
        if (!term) return;

        clearTimeout(_hideTimer);

        const lang = (typeof AppState !== 'undefined' ? AppState.get('language') : null) || 'hy';
        const name = lang === 'en' ? term.en : (lang === 'hy' && term.hy ? term.hy : term.ru);
        const simple = lang === 'en' ? (term.simple_en || term.simple)
            : (lang === 'hy' && term.simple_hy ? term.simple_hy : term.simple);
        const catLabel = _getCategoryLabel(term.category, lang);
        const linkText   = typeof t === 'function' ? t('gloss.openLink') : (lang === 'en' ? '📖 Open in glossary →' : lang === 'hy' ? '📖 Բառarанум бацел →' : '📖 Открыть в словаре →');
        const closeTitle = typeof t === 'function' ? t('ui.close') : (lang === 'en' ? 'Close' : lang === 'hy' ? 'Փakел' : 'Закрыть');

        const tip = getTooltip();
        tip.innerHTML = `
            <div style="
                padding: 14px 16px 10px;
                border-bottom: 1px solid var(--border, rgba(255,255,255,0.08));
                display: flex;
                align-items: baseline;
                gap: 8px;
                flex-wrap: wrap;
            ">
                <span style="font-size:15px;font-weight:700;color:var(--text,#fff);">${_escH(name)}</span>
                <span style="
                    font-size:11px;font-weight:600;
                    color: var(--accent,#a1a364);
                    background: rgba(161,163,100,0.12);
                    padding: 2px 8px; border-radius: 5px;
                ">${_escH(term.en)}</span>
            </div>
            <div style="
                font-size:11px;color:var(--text-muted,#888);
                text-transform:uppercase;letter-spacing:.07em;
                padding: 6px 16px 0;
            ">${_escH(catLabel)}</div>
            <div style="
                font-size:13px;color:var(--text-muted,#888);
                line-height:1.6;
                padding: 6px 16px 12px;
            ">${_escH(simple)}</div>
            <div style="
                padding: 8px 16px 12px;
                border-top: 1px solid var(--border, rgba(255,255,255,0.08));
                display: flex;
                justify-content: space-between;
                align-items: center;
            ">
                <a href="glossary.html#term-${_escH(term.id)}"
                   style="font-size:12px;color:var(--accent,#a1a364);text-decoration:none;">
                    ${linkText}
                </a>
                <button id="termTooltipClose" style="
                    background:transparent;border:none;
                    color:var(--text-muted,#888);font-size:16px;
                    cursor:pointer;line-height:1;padding:2px 6px;
                    border-radius:5px;transition:color .15s;
                " title="${closeTitle}">✕</button>
            </div>
        `;

        tip.style.pointerEvents = 'all';
        // Принудительный reflow перед анимацией
        tip.getBoundingClientRect();
        tip.style.opacity = '1';
        tip.style.transform = 'translateY(0)';

        document.getElementById('termTooltipClose')?.addEventListener('click', hideTooltip);
    }

    function hideTooltip() {
        if (!_tooltipEl) return;
        _tooltipEl.style.opacity = '0';
        _tooltipEl.style.transform = 'translateY(10px)';
        _tooltipEl.style.pointerEvents = 'none';
    }

    // ──────────────────────────────────────────────────────────────────
    // СТИЛИ для .term-link
    // ──────────────────────────────────────────────────────────────────

    function injectStyles() {
        if (document.getElementById('termTooltipStyles')) return;
        const style = document.createElement('style');
        style.id = 'termTooltipStyles';
        style.textContent = `
            .term-link {
                color: var(--accent, #a1a364);
                border-bottom: 1px dashed var(--accent, #a1a364);
                cursor: pointer;
                transition: background 0.15s, color 0.15s;
                border-radius: 2px;
                padding: 0 1px;
            }
            .term-link:hover {
                background: rgba(161, 163, 100, 0.12);
                color: var(--accent, #a1a364);
            }
        `;
        document.head.appendChild(style);
    }

    // ──────────────────────────────────────────────────────────────────
    // ИНИЦИАЛИЗАЦИЯ
    // ──────────────────────────────────────────────────────────────────

    function initTermTooltip() {
        // glossary.js должен уже объявить GLOSSARY_TERMS
        if (typeof GLOSSARY_TERMS === 'undefined') {
            // Пробуем снова через 200 мс (скрипты могут загружаться параллельно)
            setTimeout(initTermTooltip, 200);
            return;
        }

        injectStyles();

        const termMap = buildTermMap();
        const sortedPhrases = buildSortedPhrases(termMap);

        // Аннотируем основной контент
        const mainContent = document.querySelector('.main-content') || document.querySelector('main') || document.body;
        annotateContainer(mainContent, termMap, sortedPhrases);

        // Делегированный обработчик клика на весь документ
        document.addEventListener('click', e => {
            const link = e.target.closest('.term-link');
            if (link) {
                e.preventDefault();
                e.stopPropagation();
                // Приоритет: GlossaryModal (полноэкранный поп-ап с формулой)
                const termId = link.dataset.termId || link.dataset.term;
                if (termId && window.GlossaryModal) {
                    window.GlossaryModal.open(termId);
                } else if (termId) {
                    showTooltip(termId);
                }
                return;
            }
            // Клик вне тултипа — закрываем
            if (_tooltipEl && !_tooltipEl.contains(e.target)) {
                hideTooltip();
            }
        });

        // Наблюдаем за динамически добавляемыми узлами (результаты оптимизации)
        const observer = new MutationObserver(mutations => {
            mutations.forEach(mut => {
                mut.addedNodes.forEach(node => {
                    if (node.nodeType === 1) {
                        // Небольшая задержка чтобы innerHTML успел сформироваться
                        setTimeout(() => annotateContainer(node, termMap, sortedPhrases), 50);
                    }
                });
            });
        });
        observer.observe(document.body, { childList: true, subtree: true });
    }

    // ──────────────────────────────────────────────────────────────────
    // УТИЛИТЫ
    // ──────────────────────────────────────────────────────────────────

    function _escH(s) {
        return String(s)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;');
    }

    function _getCategoryLabel(cat, lang) {
        const map = {
            ru: { 'Все': 'Все', 'Доходность': 'Доходность', 'Риск': 'Риск', 'Коэффициенты': 'Коэффициенты', 'Методы оптимизации': 'Методы оптимизации', 'Портфельная теория': 'Портфельная теория' },
            en: { 'Все': 'All', 'Доходность': 'Returns', 'Риск': 'Risk', 'Коэффициенты': 'Ratios', 'Методы оптимизации': 'Optimization', 'Портфельная теория': 'Portfolio Theory' },
            hy: { 'Все': 'Բոլոր', 'Доходность': 'Եկամուտ', 'Риск': 'Ռիսկ', 'Коэффициенты': 'Գործ-ներ', 'Методы оптимизации': 'Օպտիմ.', 'Портфельная теория': 'Պ. տեսություն' },
        };
        return ((map[lang] || map.ru)[cat]) || cat;
    }

})();
