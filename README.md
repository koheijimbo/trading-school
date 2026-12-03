# oculus veritas

為替・株式取引に効くニュースと、政権・議会・日銀の構造、世界の資金の流れを毎日まとめる日報です（旧名：政局×マーケット日報）。
このブランチ（`gh-pages`）の内容が GitHub Pages でそのまま公開されます。

公開URL: https://koheijimbo.github.io/trading-school/

## 構成

| パス | 内容 |
|---|---|
| `index.html` | ページ本体。下のデータを読み込んで表示する |
| `data/briefings/YYYY-MM-DD.json` | その日の号。1日1ファイル |
| `data/structure.json` | 政権・議会・日銀の構造。人事や議席が動いた日だけ直す |
| `data/videos.json` | 「ニュース動画」に並べるYouTubeのライブ配信（地域・局名・チャンネルID）。手で編集してよい |
| `assets/world.json` | 「世界の資金の流れ」の地図（SVGのパスを書き出したもの）。`scripts/build_map.mjs` で作る |
| `oculus-veritas.html` | ページとすべてのデータを1つにまとめたHTML。サーバーなしで開ける。取り込みのたびに作り直す |
| `data/index.json` | 号の一覧。手で編集せず、下のスクリプトで作り直す |
| `scripts/build_index.py` | `data/index.json` を作り直し、データの形を検査する |
| `scripts/import_export.py` | Claude 上の控えから書き出した号を `data/` に取り込む |
| `scripts/build_standalone.py` | `oculus-veritas.html` を作り直す |

## 更新の流れ

1. 毎日17:47ごろ（日本時間）に、Claude のスケジュールタスクがその日の号を作り、Claude 上の非公開の控えに保存する。ここではまだ公開されない
2. 内容を確認し、Claude のチャットで「日報を公開して」と伝える
3. Claude が控えを書き出し、`python3 scripts/import_export.py <書き出し先>` で `data/` に取り込み、このブランチにコミットしてプッシュする
4. 1〜2分で公開URLに反映される

`scripts/import_export.py` は取り込みのあと `scripts/build_index.py` と `scripts/build_standalone.py` も実行する。
号のファイルを手で直した場合は `python3 scripts/build_index.py` を実行してからコミットする。

## テクニカル・総合採点・通貨の動き（data/market/）

| パス | 内容 |
|---|---|
| `data/market/closes.json` | 日足終値の蓄積（通貨ETF FXY/FXE/FXB、GLD、UUP、BTC-USD、SPY、IEF、TIP、HYG）と、ECB参照レート（主要7通貨）。毎日の定時タスクが Claude 上の控え（collection `market` / doc `closes`）に追記し、「日報を公開して」のときにここへ取り込む |
| `data/market/market.json` | `scripts/build_market.py` が closes.json から作る。日付ごとの SMA20/50/200 の方向、主要通貨の対ドル変化、信用・暗号資産・ドルの騰落、ドル円・ユーロドル・金・ビットコインの総合採点 |

- ページは号の日付より前で最も新しい日のデータを使う（例：11/23（月）の号は 11/20（金）の米国終値）
- ドル円・ユーロドル・ポンドドル・金・ドル指数は米国上場ETFの終値で代用（ドル円は FXY の逆数）。方向を見るためのもので、実際のレートとは少しずれる
- 採点は機械的なルール（`scripts/build_market.py` の METHOD）で、売買の推奨ではない

## 日足テクニカル早見表（data/tech/）

- 別ページ「日足テクニカル早見表」（https://claude.ai/artifact/FmnZTfH7KFgHtAjQwVny9d）のデータベース `tech/daily` を、「日報を公開して」のときに書き出して `data/tech/<asOf>.json` に写す（`scripts/import_export.py` が書き出し先の `tech/daily.json` を読む）
- `data/tech/index.json` は写した日付の一覧。ページは号の日付以前で最も新しいものを表示する
- 9銘柄（ドル円・ユーロ円・ユーロドル・ポンドドル・金・銀・ビットコイン・イーサリアム・ソラナ）の現在値、25/75/200日線、RSI(14)、60日レンジ

## 世界の資金の流れ

号に `flows` があればそれを使い、なければ市況タイル（日経平均・TOPIX・NYダウ・ナスダック・長期金利・WTI・ドル円、あれば btc）の数値から自動で計算する。

```json
"flows": {
  "asOf": "11/24 17時",
  "basis": "対ドル変化率は前日17時比（出典: …）",
  "currencies": [{"code": "EUR", "pctVsUsd": -0.21}, {"code": "JPY", "pctVsUsd": 0.15}],
  "assets": [{"id": "credit", "pct": -0.3, "note": "米ハイイールド債ETF（HYG）"}, {"id": "crypto", "pct": 1.8, "note": "ビットコイン"}]
}
```

- `currencies` の `code` は USD 以外の EUR, JPY, GBP, CHF, CNY, AUD, CAD。`pctVsUsd` はその通貨が対ドルで何%上がったか（円高なら +）
- `assets` の `id` は equity, bonds, credit, commodity, crypto, cash, fx。`pct` は1日の騰落率（%）。bonds だけは「−（10年債利回りの変化bp）÷5」（利回り低下なら +）
- 図は値動きの向きを資金の移動とみなした目安で、資金フロー統計ではない

## 注意

本ページは情報提供を目的としたものであり、特定の金融商品の売買を推奨するものではありません。
