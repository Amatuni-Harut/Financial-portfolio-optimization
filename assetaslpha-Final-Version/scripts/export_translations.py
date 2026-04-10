"""
scripts/export_translations.py
───────────────────────────────
frontend/js/translations.js → translations.xlsx

Использование:
    python scripts/export_translations.py               # → translations.xlsx в корне
    python scripts/export_translations.py out/my.xlsx   # явный путь
"""
import re
import sys
from pathlib import Path

try:
    import pandas as pd
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
except ImportError:
    print("❌ Установите: pip install pandas openpyxl")
    sys.exit(1)

ROOT = Path(__file__).resolve().parent.parent
SRC  = ROOT / "frontend" / "js" / "translations.js"


def parse_js(path: Path) -> dict[str, dict[str, str]]:
    src = path.read_text(encoding="utf-8")

    ru_start = src.index("ru: {") + 5
    en_start = src.index("en: {")
    hy_start = src.index("hy: {")

    blocks = {
        "ru": src[ru_start:en_start],
        "en": src[en_start + 5:hy_start],
        "hy": src[hy_start + 5:],
    }

    pattern = re.compile(r'"([\w.]+)"\s*:\s*"((?:[^\\"]|\\.)*)"')
    result = {}
    for lang, block in blocks.items():
        result[lang] = {}
        for m in pattern.finditer(block):
            key = m.group(1)
            val = (m.group(2)
                   .replace('\\"', '"')
                   .replace("\\n", "\n")
                   .replace("\\\\", "\\"))
            result[lang][key] = val
    return result


SECTION_MAP = {
    "nav": "🧭 Навигация", "common": "⚙️ Общие", "settings": "⚙️ Настройки",
    "market": "📈 Скринер рынка", "sector": "🏭 Секторы", "dashboard": "💼 Портфель",
    "modal": "📦 Модальное окно", "res": "📊 Результаты", "hist": "📋 История",
    "gloss": "📚 Глоссарий", "about": "ℹ️ О проекте", "dash": "💼 Валидация",
    "tbl": "📋 Таблица активов", "ui": "🖥 UI", "api": "🔌 API ошибки",
    "login": "🔐 Авторизация", "chart": "📉 Графики", "mkt": "📈 Рынок",
    "toast": "🔔 Тосты", "model": "🧮 Параметры модели", "period": "📅 Периоды",
    "algo": "🤖 Алгоритмы", "assets": "📦 Активы", "actions": "▶️ Действия",
    "assess": "✅ Оценки", "instr": "📖 Инструкция", "currency": "💱 Валюта",
}


def classify(key: str, val: str) -> str:
    if "\\\\" in val or "\\frac" in val or "\\sigma" in val or "\\mathrm" in val:
        return "FORMULA"
    if "{" in val and "}" in val:
        return "INTERPOLATION"
    return "TEXT"


def export(data: dict, out_path: Path):
    ru_keys = list(data["ru"].keys())
    en = data.get("en", {})
    hy = data.get("hy", {})

    rows = []
    for key in ru_keys:
        ru_v = data["ru"][key]
        rows.append({
            "Key":            key,
            "Russian (RU)":   ru_v,
            "English (EN)":   en.get(key, ""),
            "Armenian (HY)":  hy.get(key, ""),
            "Тип":            classify(key, ru_v),
            "_section":       SECTION_MAP.get(key.split(".")[0], f"❓ {key.split('.')[0]}"),
        })

    df = pd.DataFrame(rows)

    # Стили
    BRAND  = "1B5E8B"
    ACCENT = "2980B9"
    thin   = Side(style="thin", color="BBBBBB")
    border = Border(top=thin, bottom=thin, left=thin, right=thin)

    with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
        # ── Лист Translations ──────────────────────────────────────────
        df_out = df[["Key", "Russian (RU)", "English (EN)", "Armenian (HY)", "Тип"]]
        df_out.to_excel(writer, sheet_name="Translations", index=False, startrow=2)

        ws = writer.sheets["Translations"]

        # Заголовок
        ws.merge_cells("A1:E1")
        c = ws["A1"]
        c.value = "AssetAlpha — Таблица переводов  |  НЕ РЕДАКТИРОВАТЬ Key и Тип"
        c.font  = Font(name="Arial", bold=True, size=12, color="FFFFFF")
        c.fill  = PatternFill("solid", fgColor=BRAND)
        c.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 24

        # Заголовки столбцов
        for col_idx, col_name in enumerate(["Key","Russian (RU)","English (EN)","Armenian (HY)","Тип"], 1):
            cell = ws.cell(row=3, column=col_idx)
            cell.font  = Font(name="Arial", bold=True, size=10, color="FFFFFF")
            cell.fill  = PatternFill("solid", fgColor=ACCENT)
            cell.alignment = Alignment(horizontal="center")

        # Ширины
        ws.column_dimensions["A"].width = 34
        ws.column_dimensions["B"].width = 44
        ws.column_dimensions["C"].width = 44
        ws.column_dimensions["D"].width = 38
        ws.column_dimensions["E"].width = 16

        # Стили строк данных
        FILL_ALT     = PatternFill("solid", fgColor="F7FBFF")
        FILL_FORMULA = PatternFill("solid", fgColor="FEF9E7")
        FILL_INTERP  = PatternFill("solid", fgColor="E9F7EF")

        for ri, (_, row_data) in enumerate(df.iterrows(), 4):
            row_type = row_data["Тип"]
            fill = (FILL_FORMULA if row_type == "FORMULA"
                    else FILL_INTERP if row_type == "INTERPOLATION"
                    else (FILL_ALT if ri % 2 == 0 else PatternFill()))
            for ci in range(1, 6):
                cell = ws.cell(row=ri, column=ci)
                cell.fill   = fill
                cell.border = border
                cell.alignment = Alignment(
                    horizontal="left" if ci < 5 else "center",
                    vertical="top", wrap_text=(ci in (2, 3, 4))
                )
                type_colors = {"FORMULA": "D35400", "INTERPOLATION": "1B7B34", "TEXT": "5D6D7E"}
                cell.font = Font(
                    name="Courier New" if ci == 1 else "Arial",
                    size=9 if ci == 1 else 10,
                    bold=(ci == 5),
                    color=type_colors.get(row_type, "1A1A2E") if ci == 5 else ("5D6D7E" if ci == 1 else "1A1A2E")
                )

        ws.auto_filter.ref = f"A3:E{3 + len(df)}"
        ws.freeze_panes = "A4"

        # ── Лист Инструкция ────────────────────────────────────────────
        ws2 = writer.book.create_sheet("Инструкция")
        ws2.column_dimensions["A"].width = 22
        ws2.column_dimensions["B"].width = 66
        legend = [
            ("AssetAlpha i18n", "Инструкция для переводчика — v2.4"),
            ("", ""),
            ("ПРАВИЛА:", ""),
            ("Key",           "Не редактировать! Это идентификатор в коде."),
            ("Russian (RU)",  "Исходный текст. Менять только при опечатке."),
            ("English (EN)",  "Переведите пустые ячейки на английский."),
            ("Armenian (HY)", "Переведите пустые ячейки на армянский."),
            ("Тип",           "Автоматически: TEXT / FORMULA / INTERPOLATION"),
            ("", ""),
            ("ТИПЫ:", ""),
            ("TEXT",            "Обычный текст — переводить свободно."),
            ("FORMULA",         "LaTeX-формула — НЕ переводить, скопировать из RU."),
            ("INTERPOLATION",   "Содержит {переменные} — сохраните {скобки}."),
            ("", ""),
            ("ГЕНЕРАЦИЯ:", ""),
            ("→ translations.js", "python scripts/generate_translations.py translations.xlsx"),
            ("← экспорт",        "python scripts/export_translations.py"),
        ]
        for i, (a, b) in enumerate(legend, 1):
            ca = ws2.cell(row=i, column=1, value=a)
            cb = ws2.cell(row=i, column=2, value=b)
            is_header = a.endswith(":") or a == "AssetAlpha i18n"
            ca.font = Font(bold=is_header, size=11 if a == "AssetAlpha i18n" else 10,
                           color=BRAND if is_header else "555555", italic=not is_header and bool(a))
            cb.font = Font(size=10, color="1A1A2E")
            ca.alignment = Alignment(vertical="top")
            cb.alignment = Alignment(vertical="top", wrap_text=True)

    print(f"✅ Экспортировано {len(ru_keys)} ключей → {out_path.relative_to(ROOT)}")


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "translations.xlsx"
    if not SRC.exists():
        print(f"❌ Не найден: {SRC}")
        sys.exit(1)
    print(f"📖 Читаю: {SRC.relative_to(ROOT)}")
    data = parse_js(SRC)
    for lang, keys in data.items():
        print(f"   {lang.upper()}: {len(keys)} ключей")
    export(data, out)


if __name__ == "__main__":
    main()
