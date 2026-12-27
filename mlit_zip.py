#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
input/mlit/ に置かれた zip（不動産情報ライブラリの東京都の取引データ。2本）を確かめて、
取引CSVを入れ替える。問題があれば何も変えずに止まる（終了コード1）。

確かめること
  1 種類が3つそろっている（中古マンション等／宅地(土地)／宅地(土地と建物)）
  2 2本の中身が同じでない
  3 東京都だけ
  4 どちらも同じ期間で、連続した4四半期
  5 取引価格情報と成約価格情報の両方が入っている
  6 今のCSVより古い期間でない
  7 件数が今の半分未満に減っていない
合格したら Tokyo_<始>_<終>_land.csv ／ _mansion.csv に分けて書き、古いCSVとzipを消す。
"""
import csv, glob, hashlib, io, os, re, sys, zipfile

DIR = sys.argv[1] if len(sys.argv) > 1 else 'input/mlit'
KINDS = {'中古マンション等': 'mansion', '宅地(土地)': 'land', '宅地(土地と建物)': 'land'}
PRICE = ('不動産取引価格情報', '成約価格情報')
PERIOD = re.compile(r'(20\d\d)年第(\d)四半期')
JA = {'mansion': '中古マンション等', 'land': '宅地（土地及び土地と建物）'}


def stop(msg):
    print(f'::error title=取引データを入れ替えていません::{msg}')
    sys.exit(1)


def output(key, val):
    p = os.environ.get('GITHUB_OUTPUT')
    if p:
        with open(p, 'a') as f:
            f.write(f'{key}={val}\n')


def rows(raw, name):
    for enc in ('cp932', 'utf-8-sig'):
        try:
            r = list(csv.DictReader(io.StringIO(raw.decode(enc))))
        except UnicodeDecodeError:
            continue
        if r and {'種類', '取引時期', '都道府県名', '価格情報区分'} <= set(r[0]):
            return r
    stop(f'{name} が不動産情報ライブラリの取引CSVとして読めません。')


def qnum(s, name):
    m = PERIOD.match(s or '')
    if not m:
        stop(f'{name} に読めない取引時期があります：{s!r}')
    return int(m.group(1)) * 4 + int(m.group(2)) - 1


def label(n):
    return f'{n // 4}年第{n % 4 + 1}四半期'


def look(raw, name):
    """1本のCSVの系統・四半期・件数。系統が混ざっていれば止まる"""
    r = rows(raw, name)
    kinds = {x['種類'] for x in r}
    groups = {KINDS[k] for k in kinds if k in KINDS}
    if len(groups) != 1:
        stop(f'{name} の種類が想定と違います：{"・".join(sorted(kinds))}')
    return {'name': name, 'raw': raw, 'g': groups.pop(), 'kinds': kinds, 'n': len(r),
            'q': sorted({qnum(x['取引時期'], name) for x in r}),
            'pref': {x['都道府県名'] for x in r}, 'price': {x['価格情報区分'] for x in r}}


def main():
    zips = sorted(glob.glob(os.path.join(DIR, '*.zip')))
    if not zips:
        print('zip はありません。今のCSVをそのまま使います。')
        output('found', 'false')
        return
    new = []
    for z in zips:
        base = os.path.basename(z)
        try:
            with zipfile.ZipFile(z) as f:
                names = [n for n in f.namelist() if n.lower().endswith('.csv')]
                raws = [f.read(n) for n in names]
        except zipfile.BadZipFile:
            stop(f'{base} が壊れています。ダウンロードし直してください。')
        if not raws:
            stop(f'{base} にCSVが入っていません。')
        new += [look(raw, base) for raw in raws]

    if len({hashlib.sha256(x['raw']).hexdigest() for x in new}) < len(new):
        stop('2本の中身が同じです（' + JA[new[0]['g']] + '）。もう1種類をダウンロードしてください。')
    for g in JA:
        n = sum(x['g'] == g for x in new)
        if n == 0:
            stop(f'「{JA[g]}」のzipがありません。もう1本を置けば自動でやり直します。')
        if n > 1:
            stop(f'「{JA[g]}」のzipが{n}本あります。input/mlit/ の古い方のzipを消してください。')
    miss = set(KINDS) - set().union(*(x['kinds'] for x in new))
    if miss:
        stop(f'「{"・".join(sorted(miss))}」の取引が入っていません。')
    for x in new:
        if x['pref'] != {'東京都'}:
            stop(f'{x["name"]} に東京都以外が入っています。')
        lack = [p for p in PRICE if p not in x['price']]
        if lack:
            stop(f'{x["name"]} に「{lack[0]}」が入っていません。取引価格と成約価格の両方を選んでください。')
    q = new[0]['q']
    if any(x['q'] != q for x in new):
        stop('2本の期間が違います：' + '／'.join(f'{x["name"]} {label(x["q"][0])}〜{label(x["q"][-1])}' for x in new))
    if q != list(range(q[0], q[0] + 4)):
        stop(f'期間が連続した4四半期ではありません：{"・".join(label(n) for n in q)}')

    olds = sorted(glob.glob(os.path.join(DIR, '*.csv')))
    cur = [look(open(p, 'rb').read(), os.path.basename(p)) for p in olds]
    if cur:
        last = max(x['q'][-1] for x in cur)
        if q[-1] < last:
            stop(f'今のデータ（{label(last)}まで）より古い期間です：{label(q[0])}〜{label(q[-1])}')
        for x in new:
            was = sum(c['n'] for c in cur if c['g'] == x['g'])
            if x['n'] * 2 < was:
                stop(f'「{JA[x["g"]]}」の件数が半分未満に減っています：{was:,}件 → {x["n"]:,}件')

    # ここから先で初めてファイルを変える
    code = lambda n: f'{n // 4}{n % 4 + 1}'
    for p in olds + zips:
        os.remove(p)
    for x in new:
        path = os.path.join(DIR, f'Tokyo_{code(q[0])}_{code(q[-1])}_{x["g"]}.csv')
        with open(path, 'wb') as f:
            f.write(x['raw'])
        print(f'入れ替え：{os.path.basename(path)}  {x["n"]:,}件')
    print(f'対象期間：{label(q[0])}〜{label(q[-1])}')
    output('found', 'true')


if __name__ == '__main__':
    main()
