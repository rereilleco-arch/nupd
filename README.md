# noitas データ更新リポジトリ

四半期ごとに、MLIT取引価格CSV＋FUDOSAN DBから駅データを再生成し、WordPressが取り込む公開CSVを更新する。

## 使い方(四半期に1回)
1. 不動産情報ライブラリで、東京都・4四半期ぶん・取引価格と成約価格の両方を選び、種類ごとに zip を2本ダウンロード
   - 中古マンション等
   - 宅地（土地及び土地と建物）
2. zip のまま2本を `input/mlit/` にアップロード（名前はそのままでよい。古いCSVも消さなくてよい）
3. あとは自動：`mlit_zip.py` が中身を確かめてCSVを入れ替え、そのまま集計が走る
   - 種類が足りない・2本が同じ中身・期間が違う などの時は、何も変えずに止まり、理由が Actions の画面に出る
4. `output/` のCSVが更新され、WordPress が半日以内に自動で取り込む

## 初期設定
- Settings → Secrets and variables → Actions → New repository secret
  - `FUDOSANDB_API_KEY` = FUDOSAN DB のAPIキー
- リポジトリは public(WPがrawで取得するため)

## WordPressに設定するURL(rawの固定URL)
- `https://raw.githubusercontent.com/<ユーザー名>/<リポジトリ名>/main/output/station_prices.csv`
- `https://raw.githubusercontent.com/<ユーザー名>/<リポジトリ名>/main/output/fudosan_enrichment.csv`
