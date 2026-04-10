"""
scripts/generate_translations.py
─────────────────────────────────
Excel/CSV → frontend/js/translations.js

Использование:
    python scripts/generate_translations.py                  # читает translations.xlsx
    python scripts/generate_translations.py my_file.xlsx     # указать файл явно

Формат Excel (см. assetalpha_translations.xlsx):
    Столбцы: Key | Russian (RU) | English (EN) | Armenian (HY)
    - Строки начинающиеся с # — комментарии, пропускаются
    - Пустая ячейка EN/HY → fallback на значение RU
    - LaTeX-формулы (FORMULA) — одинаковы для всех языков
"""
import sys
import json
from pathlib import Path

try:
    import pandas as pd
except ImportError:
    print("❌ Установите pandas: pip install pandas openpyxl")
    sys.exit(1)

ROOT = Path(__file__).resolve().parent.parent
OUT  = ROOT / "frontend" / "js" / "translations.js"

LANGS = ["ru", "en", "hy"]
COL   = {
    "ru": "Russian (RU)",
    "en": "English (EN)",
    "hy": "Armenian (HY)",
}

HEADER = """\
/**
 * translations.js — Система локализации интерфейса AssetAlpha.
 * Сгенерировано автоматически скриптом scripts/generate_translations.py
 *
 * Использование:
 *   <span data-i18n="nav.portfolio">Портфель</span>
 *   applyTranslations('en') — применит английский
 *
 * НЕ РЕДАКТИРОВАТЬ ВРУЧНУЮ — правьте translations.xlsx и перегенерируйте.
 */

"""

FOOTER = """
/**
 * t(key) — возвращает перевод для текущего языка (или fallback на ru).
 */
function t(key) {
    const lang = (typeof AppState !== 'undefined' ? AppState.get('language') : null) || 'ru';
    const dict = TRANSLATIONS[lang] || TRANSLATIONS['ru'] || {};
    return dict[key] ?? TRANSLATIONS['ru']?.[key] ?? key;
}

/**
 * applyTranslations(lang) — обновляет все элементы с data-i18n атрибутом.
 */
function applyTranslations(lang) {
    const target = lang || (typeof AppState !== 'undefined' ? AppState.get('language') : 'ru') || 'ru';
    const dict = TRANSLATIONS[target] || TRANSLATIONS['ru'] || {};

    document.querySelectorAll('[data-i18n]').forEach(el => {
        const key = el.getAttribute('data-i18n');
        const val = dict[key] ?? TRANSLATIONS['ru']?.[key];
        if (val !== undefined) {
            if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') {
                el.placeholder = val;
            } else {
                el.textContent = val;
            }
        }
    });

    document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
        const key = el.getAttribute('data-i18n-placeholder');
        const val = dict[key] ?? TRANSLATIONS['ru']?.[key];
        if (val !== undefined) el.placeholder = val;
    });

    // Notify glossary and other dynamic components to re-render
    document.dispatchEvent(new CustomEvent('aa:languageChanged', { detail: { lang: target } }));
}
"""


def load_excel(path: Path) -> dict[str, dict[str, str]]:
    df = pd.read_excel(path, dtype=str, sheet_name="Translations")
    df = df.fillna("")

    result: dict[str, dict[str, str]] = {lang: {} for lang in LANGS}

    for _, row in df.iterrows():
        key = str(row.get("Key", "")).strip()
        if not key or key.startswith("#") or key.startswith("🧭") or key.startswith("⚙"):
            continue  # пропускаем разделители и комментарии

        ru_val = str(row.get(COL["ru"], "")).strip()
        for lang in LANGS:
            val = str(row.get(COL[lang], "")).strip()
            result[lang][key] = val if val else ru_val  # fallback на RU

    return result


def dict_to_js(data: dict[str, dict[str, str]]) -> str:
    parts = []
    for lang, keys in data.items():
        # json.dumps даёт правильное экранирование
        inner = json.dumps(keys, ensure_ascii=False, indent=8)
        parts.append(f"    {lang}: {inner}")
    body = ",\n".join(parts)
    return f"const TRANSLATIONS = {{\n{body}\n}};\n"


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "translations.xlsx"
    if not src.exists():
        print(f"❌ Файл не найден: {src}")
        print("   Передайте путь явно: python scripts/generate_translations.py path/to/file.xlsx")
        sys.exit(1)

    print(f"📖 Читаю: {src}")
    data = load_excel(src)

    total = sum(len(v) for v in data.values())
    for lang, keys in data.items():
        print(f"   {lang.upper()}: {len(keys)} ключей")

    js = HEADER + dict_to_js(data) + FOOTER

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(js, encoding="utf-8")
    print(f"✅ Записано {total} переводов → {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
