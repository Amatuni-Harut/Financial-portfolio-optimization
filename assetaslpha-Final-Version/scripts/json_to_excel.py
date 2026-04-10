#!/usr/bin/env python3
# scripts/json_to_excel.py — AssetAlpha v2.5
# ─────────────────────────────────────────────────────────────────────────────
# Конвертер: JSON-файлы локалей → Excel (для редактирования переводчиком).
# Обратный конвертер: translations_to_json.py
#
# ИСПОЛЬЗОВАНИЕ:
#   python json_to_excel.py
#   python json_to_excel.py --locales frontend/locales --out translations.xlsx
# ─────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def flatten_one_level(obj: dict, prefix: str = '') -> dict[str, str]:
    """Разворачивает {'nav': {'portfolio': 'Портфель'}} → {'nav.portfolio': 'Портфель'}.
    Только один уровень вложенности — остаток ключа сохраняется как есть.
    """
    result = {}
    for k, v in obj.items():
        full_key = f'{prefix}.{k}' if prefix else k
        if isinstance(v, dict):
            for subk, subv in v.items():
                result[f'{full_key}.{subk}'] = str(subv)
        else:
            result[full_key] = str(v)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description='Конвертирует JSON-файлы локалей в Excel-таблицу.'
    )
    parser.add_argument('--locales', default='frontend/locales',
                        help='Директория с JSON-файлами (default: frontend/locales/)')
    parser.add_argument('--out', default='translations.xlsx',
                        help='Имя выходного файла (default: translations.xlsx)')
    parser.add_argument('--langs', default='ru,en,hy',
                        help='Порядок языков в таблице (default: ru,en,hy)')
    args = parser.parse_args()

    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment
        from openpyxl.utils import get_column_letter
    except ImportError:
        sys.exit('❌  Установите openpyxl:  pip install openpyxl')

    langs      = [l.strip() for l in args.langs.split(',')]
    locale_dir = Path(args.locales)

    # Загружаем и разворачиваем все языки
    data: dict[str, dict[str, str]] = {}
    for lang in langs:
        path = locale_dir / f'{lang}.json'
        if path.exists():
            with open(path, encoding='utf-8') as fh:
                data[lang] = flatten_one_level(json.load(fh))
            print(f'✅  {path}  ({len(data[lang])} ключей)')
        else:
            print(f'⚠️   Не найден {path} — пропущен')
            data[lang] = {}

    # Сортированный список всех ключей
    all_keys = sorted(
        set(k for d in data.values() for k in d),
        key=lambda k: (k.split('.')[0], k)   # группируем по разделу
    )

    # ── Создаём Excel ──────────────────────────────────────────────────────
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Translations'

    # Стили
    HDR_FILL = PatternFill('solid', fgColor='1A2332')
    HDR_FONT = Font(color='FFFFFF', bold=True, size=11)
    KEY_FILL = PatternFill('solid', fgColor='EEF2F7')
    KEY_FONT = Font(name='Courier New', size=10, color='333333')
    SEC_FILL = PatternFill('solid', fgColor='D4E6F1')
    SEC_FONT = Font(bold=True, size=10, color='1A5276')
    WRAP     = Alignment(wrap_text=True, vertical='top')

    # Заголовок
    ws.append(['key'] + langs)
    for col in range(1, len(langs) + 2):
        cell = ws.cell(row=1, column=col)
        cell.fill = HDR_FILL
        cell.font = HDR_FONT
        cell.alignment = WRAP

    # Данные
    current_section = None
    row_num = 2

    for key in all_keys:
        section = key.split('.')[0]

        # Разделитель при смене раздела
        if section != current_section:
            if current_section is not None:
                ws.append([''])
                row_num += 1
            ws.append([f'# {section.upper()}'])
            for col in range(1, len(langs) + 2):
                cell = ws.cell(row=row_num, column=col)
                cell.fill = SEC_FILL
                cell.font = SEC_FONT
            row_num += 1
            current_section = section

        row_values = [key] + [data[lang].get(key, '') for lang in langs]
        ws.append(row_values)

        # Ключ
        key_cell = ws.cell(row=row_num, column=1)
        key_cell.fill = KEY_FILL
        key_cell.font = KEY_FONT

        # Перенос строк в ячейках перевода
        for col in range(2, len(langs) + 2):
            ws.cell(row=row_num, column=col).alignment = WRAP

        row_num += 1

    # Ширина колонок
    ws.column_dimensions['A'].width = 42
    for idx in range(2, len(langs) + 2):
        ws.column_dimensions[get_column_letter(idx)].width = 48

    ws.freeze_panes = 'B2'

    out_path = Path(args.out)
    wb.save(out_path)
    print(f'\n🎉  Сохранено: {out_path}  ({len(all_keys)} ключей, {len(langs)} языка)')
    print('    Редактируйте и конвертируйте обратно:')
    print(f'    python scripts/translations_to_json.py {out_path}')


if __name__ == '__main__':
    main()
