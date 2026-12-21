**日本語** | [English](https://github.com/neguseatama/sieve-tray/blob/main/README.md)

# Sieve Tray v2.38.0

**日々のノートと、手渡し前の確認をひとつにまとめたデスクトップアプリ**

Sieve Tray はノートを書きためる道具であり、ファイルを人に渡す前に
かける確認をまとめた画面です。動作は手元のマシンだけで完結します。

- **ノートを書く・見る** — Markdown ファイルのノートフォルダを書き
  ながら、リンク・タスク・タグを読み取り専用で観察し、HTML サイト
  や電子書籍 1 冊、スライドに書き出し、添付の一覧をまとめ、ノート
  から AI へ渡す材料をつくって、返答をその場で裏取りします。
- **渡す前に確かめて隠す** — フォルダの中身を「渡すもの」と「手元に
  残すもの」に分けて書き出し、文書に隠れた文字や AI への指示文を観
  察し（Excel ブックと PowerPoint プレゼンテーションも含む）、
  提出物の比較が提出物同士の類似を報告し、テキストのフォルダ・PNG
  画像・Word 文書をルールで伏せ字にし、持ち出し前の付随情報を取り
  除きます。
- **表を匿名化して突き合わせる** — 表を決定論的な手順で匿名化し、
  公開する表と手元の表の突き合わせを観察し、2 つの CSV をキーの列
  で比べます。
- **ファイルを整える** — 名前の付け直しの予定、UTF-8 への整理、
  PDF の分割・結合・回転、ページ画像と文字認識、照合コードつきの
  ファイル一覧、公開シードでの抽選、集めた回答と自分の参照との比較。
- **画面を探す** — 「はじめに」が各画面の役割を名前で示し、ヘルプ
  は入力した質問に同梱マニュアルの文で答え、マニュアルはアプリの中
  で読め、過去の処理は 2 つの履歴画面から開き直せます。

旗が立った項目は「人が見たほうがよい」を意味します。確定した「悪事」
ではありません — 篩は観察する道具で、下で動くエンジンも判定しません。

![メインウィンドウ（はじめに）](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/main-window-ja.png)

インストール:

```bash
pip install "sieve-tray[gui]" && sieve-tray-gui
```

ビルド済みの Windows / macOS アプリは
[最新のリリース](https://github.com/neguseatama/sieve-tray/releases/latest)
にあります。macOS で初回に開かないときは、ターミナルで
`xattr -dr com.apple.quarantine /Applications/SieveTray.app` を 1 行
実行してから開き直してください（パスはアプリを置いた場所に読み替え
ます）。

---

## ✍️ ノートを書く・見る

ノートのフォルダを選んで書きます。保存は本文だけを通し、文字コード
も BOM も改行の種類も元のまま — 書いている間、ステータス行に文字数
と大きさと大体のトークン数が出ます。プレビューは描かれたノートをエ
ディタの隣に出し、リンクの状態と数式の描画がひと目でわかり、`[[` と
打つとノート名の候補が出て、12 種の同梱テンプレートに LaTeX 数式の
6 種が並びます。ノートを見る画面は同じフォルダを読み取り専用で観察
します: 所見は壊れたリンクを 1 つずつ、そのノートと行とともに名指
し、タスクはノートごとに項目を数え、ディスクには何も書きません。ノ
ートは外へも出せます: **書き出し**はノートフォルダを 1 つのリンクで
つながった HTML サイトや電子書籍（EPUB）1 冊に書き、**スライド**は
1 枚のノートをブラウザで 1 枚ずつ送るデッキに変え、**添付**はノート
が使う画像と PDF を、使われていないもの・同じ中身のものとともに一
覧にし、**材料をつくる**はノートから AI へ渡す文章を記録つきで組み
立て、**返答の裏取り**がその記録で返答を読み返し、**ブラウザで確認**
は開いているノートを MathML 描画の HTML で開き、**試し実行**は自分
のコードの断片を、終わりに消える新しい一時フォルダで 1 回だけ動かし
ます。

![ノートを書く画面](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/editor-page-ja.png)

![プレビューを隣に出したノートを書く画面](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/editor-preview-ja.png)

![ノートを見る画面](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/notes-page-ja.png)

詳しくは: [ノートを書く画面](https://github.com/neguseatama/sieve-tray/blob/main/docs/editor-page.md)、
[ノートを見る画面](https://github.com/neguseatama/sieve-tray/blob/main/docs/notes-page.md)、
[書き出しのページ](https://github.com/neguseatama/sieve-tray/blob/main/docs/export-page.md)、
[スライドのページ](https://github.com/neguseatama/sieve-tray/blob/main/docs/slides-page.md)、
[添付のページ](https://github.com/neguseatama/sieve-tray/blob/main/docs/attachments-page.md)、
[材料と返答の裏取り](https://github.com/neguseatama/sieve-tray/blob/main/docs/pack-page.md)。

## 🚪 渡す前に確かめて隠す

**共有前の書き出し**はフォルダを AI や人に渡せる形に整えます: 見え
る文章だけが外へ出て、個人情報は出現順の記号に置き換わり、共有用フ
ォルダの書き出し記録は件数とチェックサムだけを載せ、**書き出し記録
を検証**がそれを読み返します。**文書の確認**はファイルごとに隠れた
文字と AI への指示文を観察します — Excel ブックと PowerPoint プレ
ゼンテーションも同じ枠で読み、詳細ダイアログは隠れたシート・発表者
ノート・セルのコメント・文書のプロパティを種類ごとの表で答えます。
**提出物の比較**はフォルダの提出物を互いに比べ、**文章の比較**・
**コードの比較**・**全称表現の検出**が文章の言い換え・コードの構造・
根拠のない全称表現をそれぞれ受け持ちます。**マスキング**はテキスト
のフォルダ・PNG 画像・Word 文書を 1 つのルールのファイルで伏せ字に
します — 同じ値にはどのファイルでも同じ記号が付き、Word の処理は除
いたコメントと空にしたプロパティを報告し、2 つの「残す」の選択でコ
メントとプロパティを出力に残せます。**メタデータの除去**は PDF・
JPEG・PNG・Office ファイルの付随情報を取り除き、同じ文書の観察はコ
マンドラインから、コミットの前にも動きます。

![Gate の実行と検証](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/gate-result-ja.png)

![詳細ダイアログの Office 観察](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/office-detail-ja.png)

![Word 文書のマスキング結果](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/docx-mask-ja.png)

![マスキングのページ](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/mask-page-ja.png)

![メタデータの除去](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/clean-page-ja.png)

詳しくは: [この節の中身](https://github.com/neguseatama/sieve-tray/blob/main/docs/features.md)、
[記録の語彙](https://github.com/neguseatama/sieve-tray/blob/main/docs/receipt-reference.md)、
[メタデータの除去で変わるもの](https://github.com/neguseatama/sieve-tray/blob/main/docs/clean-metadata.md)、
[コマンドラインの点検](https://github.com/neguseatama/sieve-tray/blob/main/docs/check-cli.md)。

## 🔗 表を匿名化して突き合わせる

**表の匿名化**は表ファイル（CSV・JSON・XML — Excel ブックも）を同
梱エンジンに渡します: 列を調査し、測定で処理前後の単独レコード数を
比べ、仮名化のキーファイルを生成し、指定した k が届かないときは何
も書かずに拒む変換を実行します。最終確認は表が旅立つ前にエンジンの
検証を通し、**外部の表との突き合わせ**は、外部の表が公開する表に合
わせた列でどれだけ食い込むかを観察します — 0 行・1 行・2 行以上の
一致の件数、1 件一致の割合（千分率）、列を 1 つ除いたときの 1 件一
致の行。**表の比較**は 2 つの CSV を名指したキーの列で突き合わせ、
追加・変更・削除・キー重複を報告します。

![表の匿名化のページ](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/anonymize-tab-ja.png)

![外部の表との突き合わせの結果](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/crowd-link-ja.png)

![表の比較](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/table-diff-page-ja.png)

詳しくは: [この節の中身](https://github.com/neguseatama/sieve-tray/blob/main/docs/features.md)、
[表の比較](https://github.com/neguseatama/sieve-tray/blob/main/docs/table-diff.md)。

## 🧹 ファイルを整える

**名前の整理**は 1 つの規則（`{seq}`・`{stem}`・`{ext}`・`{hash8}`・
`{parent}`）で新しい名前の予定を作り、何かが書かれる前に予定を確認
させます — 適用にチェックを入れると名前を変えたコピーができ、元の
ファイルはそのまま残ります。**テキストと JSON / CSV の整理**はファ
イルを UTF-8 のそろった改行に整えます（文字コードは推測しません）。
**PDF を整える**はページ範囲ごとかページ数ごとの分割、並べた順での
結合、選んだページの 90・180・270 度の回転を行います。**ページ画像
と OCR** は選んだ PDF のページを 1 枚ずつ PNG に書き、選んだページ
や画像の文字を OS 標準の文字認識で読みます。**ファイル一覧と照合
コード**はフォルダの中身をチェックサムつきの一覧に書き出し — キー
ファイルを指定すると、キーを持つ人だけが作れる照合コードが記録に付
き、受け取る側の検証が一致を確かめます。**抽選・班分け**は公開シー
ドで名簿からくじと班を決め、誰でも同じ結果を再現でき、**応答分布を
測る**は集めた 1 単語回答を読み、宣言した参照分布との距離を表で示し
ます。

![キーファイルを指定したファイル一覧](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/manifest-page-ja.png)

![名前の予定](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/rename-plan-ja.png)

![PDF を整える](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/pdf-page-ja.png)

![テキストと JSON / CSV の整理](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/normalize-page-ja.png)

![抽選・班分け](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/draw-page-ja.png)

詳しくは: [この節の中身](https://github.com/neguseatama/sieve-tray/blob/main/docs/features.md)、
[名前の整理の手順](https://github.com/neguseatama/sieve-tray/blob/main/docs/rename-procedure.md)、
[整理の形式](https://github.com/neguseatama/sieve-tray/blob/main/docs/normalize-format.md)、
[manifest の形式](https://github.com/neguseatama/sieve-tray/blob/main/docs/manifest-format.md)、
[抽選の手順](https://github.com/neguseatama/sieve-tray/blob/main/docs/draw-procedure.md)、
[応答分布を測るページ](https://github.com/neguseatama/sieve-tray/blob/main/docs/probe-page.md)。

## 🔎 画面を探す

「はじめに」は各画面の役割を 1 文ずつ名前で示し、ファイルやフォル
ダをドロップすると、それを受け付けられる画面の候補を挙げ、選ぶと入
力欄まで埋めます。**ヘルプ**は入力した質問に、同梱マニュアルの文そ
のままで答えます — 目的のカードはそのページへ直行し、答えの「この
章を開く」はマニュアルのその節を開きます。マニュアルのページは各画
面の章を、画面の言語のまま、オフラインで読め、過去の処理は**履歴**
と**マスキング履歴**から開き直せます。

![質問に答えたヘルプのページ](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/help-page-ja.png)

詳しくは: [この節の中身](https://github.com/neguseatama/sieve-tray/blob/main/docs/features.md)。

## 📦 インストール

### 方法1: ビルド済みアプリをダウンロード（推奨）

Python は要りません。[最新のリリース](https://github.com/neguseatama/sieve-tray/releases/latest)
から、プラットフォームのビルドをダウンロードしてください — 資産の
名前はタグから決まり、`<version>` はリリースの版です:

| プラットフォーム | 資産 |
|---|---|
| Windows | `SieveTray-<version>-windows.zip` |
| macOS (Apple Silicon / M-series) | `SieveTray-<version>-macos-arm64.zip` |
| macOS (Intel) | `SieveTray-<version>-macos-intel.zip` |

展開して `SieveTray.exe` / `SieveTray.app` を実行します。Windows の
SmartScreen が一度だけ注意を出すときは、**詳細情報 → 実行**を選んで
ください。

### 方法2: ソースからインストール

```bash
git clone https://github.com/neguseatama/sieve-tray.git
cd sieve-tray
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[gui]"
python3 sieve_tray_gui.py
```

Python 3.10–3.13 が必要です（PySide6 はまだ 3.14 に対応していません）。

インストールすると、HTML と PDF の不可視テキストを読む道具（CSS 解
析の tinycss2 と cssselect2、PDF 読みの pypdf）が Sieve Lens の追加
パッケージとして一緒に入ります。

GUI なしのコアだけ（CLI やスクリプト用）:

```bash
pip install -e .
```

## 🚀 はじめて起動するとき

[最新のリリース](https://github.com/neguseatama/sieve-tray/releases/latest)
からプラットフォームの zip をダウンロードし、展開して `SieveTray`
を実行します。macOS ですぐに開かないときは、ターミナルで
`xattr -dr com.apple.quarantine /Applications/SieveTray.app` を実行
してから開き直してください（パスはアプリを置いた場所に読み替えます）
— 「unidentified developer」の注意も「破損している」注意も、この
1 行で消えます。Windows は SmartScreen の注意を一度だけ出すので
**詳細情報** → **実行**を選んでください。リリースごとに資産の隣に
`SHA256SUMS.txt` の一覧が付き、ビルドの来歴も添えられます —
`shasum -a 256 SieveTray-<version>-macos-arm64.zip`（macOS/Linux）か
`certutil -hashfile SieveTray-<version>-windows.zip SHA256`
（Windows）で確かめてから、一覧と比べてください。

## 🔬 テスト

```bash
pip install -e . pytest
pytest -v
```

試験は push ごとに Linux・Windows・macOS で動き、リリースの
workflow が版のタグごとにデスクトップアプリを組みます。README のス
クリーンショットは専用の撮影スクリプト（`tools/make_screenshots.py`）
が担い、試験は書かれた画像の集合だけを見ます。

## ⚠️ 既知の制限

1. **スキャンのコード比較は Python だけです。** コードの比較が対に
   するのは Python ファイルで、他の言語は提出物の比較が共通の方法で
   比べます。
2. **文章の比較はプレーンテキストだけです。** `.txt` / `.md` が比較
   の対象で、Word や PDF などは個別に観察するだけで、対にはなりませ
   ん。
3. **Sieve Referee の `reason` 文は日本語のみです。** 画面の言語にか
  かわらず、エンジンのしきい値が日本語に合わせて調整されているため
   で、詳細ダイアログにはその旨が表示されます。
4. **配布ビルドは開発元の確認ができません。** Windows の SmartScreen
   と macOS の Gatekeeper が初回起動で一度だけ注意を出します。
5. **旗は候補であって、確めたものではありません。** どの信号も「人が
   見たほうがよい」を意味します — 観測は道具がし、判断は人がします。
6. **マスキングの対象はテキストファイル・PNG 画像・Word 文書です。**
   PDF と JPEG のマスキングは同梱エンジンの対象外です。
7. **全称表現の検出は日本語に合わせた調整です。** 等価な全称文でも他
   の言語では発動しないことがあり、語彙は詳細ダイアログで確認できま
   す。
8. **匿名化は宣言した準識別子に対してだけ効きます。** 宣言した列・達
   成した k・単独レコード数は常に表示され、指定した k が届かないとき
   はエンジンが出力を書きません。

## 🧩 Sieve シリーズ

Sieve は、決定論的な出力・通信なし・完全な手元での動作という同じ設
計原則を共有する、依存関係ゼロのエンジン群です — 各エンジンが 1 つ
のリスクを観察または処理し、組み合わせられます:

| パッケージ | 役割 | 接続先 |
|---------|------|-------------|
| [sieve-core-engine](https://github.com/neguseatama/sieve-core) | 構造の決定論的な集約と確信度の採点 — シリーズの基底エンジン | — |
| [sieve-lens](https://github.com/neguseatama/sieve-lens) | 文書の不可視コンテンツと隠れた指示文の観察 | → redact（`--from-lens`）、→ tray |
| [sieve-scope](https://github.com/neguseatama/sieve-scope) | ソースファイル間の構造的類似の観察 | → tray |
| [sieve-referee](https://github.com/neguseatama/sieve-referee) | 文章の構造・再利用・言い換えの検査 | → tray |
| [sieve-redact](https://github.com/neguseatama/sieve-redact) | 指定領域の決定論的なマスキングと変更記録・完全性の検証 | ← lens、→ tray |
| [sieve-order](https://github.com/neguseatama/sieve-order) | 指示文の表層構造の 6 ビット観察と記録の発行 | — |
| [sieve-crowd](https://github.com/neguseatama/sieve-crowd) | 表データの決定論的な匿名化 | → tray |
| [sieve-tray](https://github.com/neguseatama/sieve-tray) | エンジンをまとめる手元のフロントエンド | ← 全エンジン |

観察 → マスキングを 1 通りで: Lens が人の目に見えないものを見つけ、
Redact が「ほかは何も変わっていない」ことを証明する記録とともに取り
除きます。

## 🎨 アプリケーションアイコン

<img src="assets/icon.png" width="96" alt="Application icon">

Design: [AURA_HYSTERICA](http://www.maroon.dti.ne.jp/clover-hp/)

## 📄 ライセンス

MIT License。詳しくは [LICENSE](https://github.com/neguseatama/sieve-tray/blob/main/LICENSE)
をご覧ください。

Copyright (c) 2026 Kai IWASAKI

## 👤 作者

* **Kai IWASAKI**
