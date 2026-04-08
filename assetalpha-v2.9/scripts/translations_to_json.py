#!/usr/bin/env python3
# scripts/translations_to_json.py — AssetAlpha v2.5
# ─────────────────────────────────────────────────────────────────────────────
# Конвертер: Excel (.xlsx) или CSV → три JSON-файла локалей.
#
# ФОРМАТ ТАБЛИЦЫ:
# key                       | ru              | en            | hy
# --------------------------|-----------------|---------------|-------
# nav.portfolio             | Портфель        | Portfolio     | ...
# errors.budget_zero        | Бюджет > 0      | Budget > 0    | ...
# api_errors.user_not_found | Не найден       | Not found     | ...
#
# ИСПОЛЬЗОВАНИЕ:
#   python translations_to_json.py translations.xlsx
#   python translations_to_json.py translations.xlsx --out frontend/locales
#   python translations_to_json.py translations.csv  --langs ru,en,hy
# ─────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _set_key(obj: dict, key: str, value: str) -> None:
    """Устанавливает значение по ключу вида 'section.subkey'.
    Первая точка — граница раздела. Остаток ключа хранится as-is.
    'nav.portfolio'       → obj['nav']['portfolio']
    'instr.step1b.title'  → obj['instr']['step1b.title']
    """
    dot = key.find('.')
    if dot == -1:
        obj[key] = value
    else:
        section = key[:dot]
        subkey  = key[dot+1:]
        if section not in obj:
            obj[section] = {}
        if isinstance(obj[section], str):
            # collision: already a scalar — promote to dict
            obj[section] = {'_': obj[section]}
        obj[section][subkey] = value


def load_table(filepath: Path, sheet: str | None = None) -> list[dict]:
    """Загружает таблицу из Excel или CSV."""
    suffix = filepath.suffix.lower()

    if suffix in {'.xlsx', '.xls', '.xlsm'}:
        try:
            import openpyxl
        except ImportError:
            sys.exit('❌  Установите openpyxl:  pip install openpyxl')
        wb = openpyxl.load_workbook(filepath, read_only=True, data_only=True)
        ws = wb[sheet] if sheet else wb.active
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            sys.exit('❌  Таблица пустая.')
        headers = [str(c).strip() if c is not None else '' for c in rows[0]]
        return [
            {headers[j]: (str(v).strip() if v is not None else '') for j, v in enumerate(row)}
            for row in rows[1:]
            if any(v is not None for v in row)
        ]

    elif suffix == '.csv':
        import csv
        with open(filepath, encoding='utf-8-sig', newline='') as fh:
            reader = csv.DictReader(fh)
            return [
                {k.strip(): (v.strip() if v else '') for k, v in row.items()}
                for row in reader if any(row.values())
            ]
    else:
        sys.exit(f'❌  Неизвестный формат: {suffix}. Поддерживаются .xlsx и .csv')


def build_json_trees(records: list[dict], langs: list[str]) -> dict[str, dict]:
    """Строит вложенные деревья {lang: {section: {subkey: value}}}."""
    trees: dict[str, dict] = {lang: {} for lang in langs}
    for row in records:
        key = row.get('key', '').strip()
        if not key or key.startswith('#'):
            continue
        for lang in langs:
            value = row.get(lang, '').strip()
            if value:
                _set_key(trees[lang], key, value)
    return trees


def main() -> None:
    parser = argparse.ArgumentParser(
        description='Конвертирует Excel/CSV с переводами в JSON-файлы локалей.'
    )
    parser.add_argument('input',  help='Путь к .xlsx или .csv файлу')
    parser.add_argument('--out',  default='frontend/locales',
                        help='Директория для JSON (default: frontend/locales/)')
    parser.add_argument('--sheet', default=None, help='Имя листа Excel')
    parser.add_argument('--langs', default='ru,en,hy',
                        help='Коды языков через запятую (default: ru,en,hy)')
    args = parser.parse_args()

    input_path = Path(args.input)
    output_dir = Path(args.out)
    langs      = [l.strip() for l in args.langs.split(',')]

    if not input_path.exists():
        sys.exit(f'❌  Файл не найден: {input_path}')

    print(f'📂  Читаю: {input_path}')
    records = load_table(input_path, sheet=args.sheet)
    print(f'   Строк с данными: {len(records)}')

    trees = build_json_trees(records, langs)

    output_dir.mkdir(parents=True, exist_ok=True)
    for lang, tree in trees.items():
        out_path = output_dir / f'{lang}.json'
        with open(out_path, 'w', encoding='utf-8') as fh:
            json.dump(tree, fh, ensure_ascii=False, indent=2)
        sections = len(tree)
        keys     = sum(len(v) if isinstance(v, dict) else 1 for v in tree.values())
        print(f'✅  {out_path}  ({sections} разделов, {keys} ключей)')

    print('\n🎉  Готово!')
    print('    Файлы обновлены в', output_dir)


if __name__ == '__main__':
    main()
