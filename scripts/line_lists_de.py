"""Section 53. German manuscripts with many short lines (lists, registers, recipe books): (b) line-edge forms by the
rule of section 49; (a) calibration of the lack-of-space measure of section 51 on their line-end form.

Selection (fixed before counting abbreviations): ReF prose manuscripts up to 1500 with 60+ short lines (<= 0.6 of
the previous line of the page). (a) For each manuscript with an end form by (b) (the one with the highest E/M): share
at the end of full and short lines; it "sees lack of space" if 30+ short ends and F >= 2 S. Calibration valid if 2+
manuscripts and at least half of those with an end form. Then S/F against the manuscript's 0.55 (section 51):
"not like an abbreviation for space" if all calibrated S/F <= 0.25; "like the scribes" if any >= 0.5.
usage: python3 -I scripts/line_lists_de.py [--real]"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import line_end_space as LES
import line_forms_de as LFD

LISTS = ['ref-mlu/F002', 'ref-mlu/F281', 'ref-mlu/F113', 'ref-mlu/F262', 'ref-mlu/F092', 'ref-mlu/F008',
         'ref-mlu/F007', 'ref-mlu/F070', 'ref-mlu/F120']
VOY_SF = 22.6 / 41.1


def main():
    args = sys.argv[1:]
    data = [(path,) + LFD.records(path) for path in LISTS]
    print('== проверка на известном ответе (правило раздела 49)')
    for path, head, R in data[:4]:
        LFD.report_in_bases(LFD.planted(R), f'{path}: заложена форма края')
        LFD.report_in_bases(LFD.shuffled(R), f'{path}: положение перемешано')
    if '--real' not in args:
        return
    print('\n== (б) формы края строки')
    ends, n = {}, {'start': 0, 'end': 0, 'both': 0}
    for path, head, R in data:
        res = LFD.report_in_bases(R, f'{path} ({head.get("date", "")[:12]})')
        n['start'] += bool(res['start']); n['end'] += bool(res['end'])
        n['both'] += bool(res['start'] and res['end'])
        if res['end']:
            ends[path] = max(res['end'], key=lambda r: r[6])[0]
    print(f'   с формой начала {n["start"]} из 9, конца {n["end"]} из 9, обеих {n["both"]} из 9')
    print('\n== (а) калибровка: доля формы конца на конце полных и коротких строк')
    cal = []
    for path, v in ends.items():
        good, sh = LES.german(path, v)
        if good:
            cal.append((path, sh['short'][0] / sh['full'][0] if sh['full'][0] else float('nan')))
    ok = len(cal) >= 2 and len(cal) >= len(ends) / 2
    print(f'   видят нехватку места {len(cal)} из {len(ends)} с формой конца -> калибровка {"годится" if ok else "НЕ ГОДИТСЯ"}')
    if ok:
        sf = [x for _, x in cal]
        v = ('не похож на сокращение ради места' if all(x <= .25 for x in sf) else
             'как у писцов' if any(x >= .5 for x in sf) else 'неопределённо')
        print('   S/F у писцов: ' + ', '.join(f'{p} {x:.2f}' for p, x in cal) + f'; у рукописи {VOY_SF:.2f} -> -m {v}')


if __name__ == '__main__':
    main()
