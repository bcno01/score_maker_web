# 譜面メーカー Web版（score_maker_web）仕様書

MIDIや歌声合成のプロジェクトファイルから、五線譜・歌詞メロ譜を作ってPDFで保存する**PWA**。デスクトップ版（[../score_maker](../score_maker/SPEC.md)）と同じ譜面を、PCやスマホのブラウザで作れる。

共通のノウハウは [../../CLAUDE.md](../../CLAUDE.md) と [../../Claude/NOTES.md](../../Claude/NOTES.md) を参照。

## 機能

読み込み形式・譜面の作り方・設定項目はデスクトップ版と同じ（[仕様はこちら](../score_maker/SPEC.md)）。違いは次のとおり。

- PDFは**印刷画面の「PDFに保存」**で作る（ベクター出力。専用ライブラリや日本語フォントの同梱が不要）。ファイル名の候補は曲名。
- ファイルは端末内で処理し、どこにも送らない（CSPで外部への通信を禁止）。
- ホーム画面に追加でき、一度開けばオフラインでも動く。
- 20MBまでのファイルを受け付ける。

## 画面とデザイン

- 最初の画面は大きな五線がそのままドロップ先。ファイルを持ってくると、指している高さに音符が乗る。
- 読み込み後は、左に設定・右に譜面（全ページを縦に並べる）。幅820px以下では、操作ボタンが下の帯、設定は下から出る板になる。
- よく使う項目（譜面の種類・パート・曲名など・大きさ）だけを常に表示し、残りは「くわしい設定」に畳む。
- 紙は常に白、まわりは端末の明暗設定に追従する。文字は端末の明朝（題名）とゴシック（操作・歌詞）で、Webフォントは読まない。

## 技術構成

素のHTML/CSS/JavaScript（ES Modules）、ビルドなし。

| ファイル | 役割 |
|---|---|
| `src/midi.js` / `src/vocal.js` / `src/loaders.js` / `src/model.js` | 読み込み（デスクトップ版のローダーの移植。ライブラリなし） |
| `src/score.js` | MusicXML生成（`score_builder.py`の移植。**出力が一致する**こと） |
| `src/engrave-worker.js` | Verovio（WASM）での組版。Web Workerで実行 |
| `src/main.js` | 画面・操作・印刷 |
| `sw.js` / `manifest.webmanifest` | PWA |
| `vendor/verovio-toolkit-wasm.js` | Verovio 6.4.1（約7.4MB、LGPL。原文は`licenses/`） |

- `vendor/`の取得元: `https://cdn.jsdelivr.net/npm/verovio@6.4.1/dist/verovio-toolkit-wasm.js`（取得時にjsDelivrが公開するSHA-256と一致することを確認済み）。差し替えたら`sw.js`の`CACHE`の番号を上げる。
- アイコンは`python gen_icons.py`で作り直せる。

## ハマりどころ

- **Verovioは日本語1文字の幅を約半分と見積もる**。歌詞とパート名の後ろに詰め物（〓）を足し、組版後のSVGから取り除いている（デスクトップ版と同じ）。
- 1小節に16分音符が詰まり歌詞も長いと、文字を160%にしたとき行の幅に収まらず重なる。
- **組版結果のSVGは`class="note"`などの一般的なクラス名を使う**。画面側のCSSで同じ名前（`.note`）を使ったら、符頭・符尾・歌詞がまとめて消えた。画面側のクラス名は衝突しない名前にする。
- 譜面の仕様を変えるときは、`score_builder.py`と`score.js`の**両方**を直し、`tools/make_golden.py`を実行して`tests/test.html`が全件成功することを確認する。
- 画面なしブラウザの`--print-to-pdf`は組版の完了を待たず白紙になる。印刷の確認はDevToolsプロトコルで完了を待ってから`Page.printToPDF`を呼ぶ。

## 動作確認

```
python -m http.server 8006 --directory Projects/score_maker_web
```

`http://localhost:8006/` を開く。テストは `http://localhost:8006/tests/test.html`（Python版の出力との突き合わせと、壊れた入力）。

## 公開

- リポジトリ: https://github.com/bcno01/score_maker_web （Public、2026-12-06作成）
- 公開URL（GitHub Pages、`main`ブランチのルート）: https://bcno01.github.io/score_maker_web/ 。`https`なのでPWAとしてインストールできる。
- 更新は`main`へpushすると反映される。本体はネットワーク優先なのでそのまま新しくなるが、**`vendor/`を差し替えたときは`sw.js`の`CACHE`の番号を上げる**。
- デスクトップ版はこのリポジトリに含めていない（`../score_maker`へのリンクと`tools/make_golden.py`は手元の環境でのみ使える）。

## 未確認・制限

- 各ソフトの**実際のプロジェクトファイルでは未確認**（形式の知識に基づいて作った合成サンプルでのみ確認）。
- **実機のスマホ・iOS Safariでは未確認**（特にホーム画面に追加した状態での印刷）。PCのChromium系で画面幅を変えて確認した。
