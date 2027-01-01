**日本語** | [English](https://github.com/neguseatama/sieve-tray/blob/main/README.md)

# Sieve Tray v2.57.0

**日々のノートと、人に渡す前の確認をひとつにまとめたデスクトップアプリ**

Sieve Tray は、ノートを書きためる道具と、ファイルを人に渡す前にかける
確認を、ひとつの画面にまとめたアプリです。動作は手元のマシンだけで
完結します。

- **ノートを書く・見る**
  Markdown ファイルのノートフォルダを書きながら、リンク・タスク・タグを
  読み取り専用で見られます。月間カレンダーも開け、HTML サイトや電子書籍 1 冊、スライドへの
  書き出しと、AI へ渡す材料づくりもできます。
- **渡す前に確かめて隠す**
  フォルダの中身を「渡すもの」と「手元に残すもの」に分けて書き出します。
  文書に隠れた文字や AI への指示文を調べ、提出物の比較やメタデータの
  除去もできます。
- **表を匿名化して突き合わせる**
  表を決定論的な手順で匿名化します。公開した表の行が、外部の表の
  いくつの行と一致するかを調べ、2 つの CSV をキーの列で比べられます。
- **ファイルを整える**
  名前の付け直しの予定や、UTF-8 への整理、PDF の分割・結合・回転を
  行えます。ページ画像と文字認識、照合コードつきのファイル一覧、
  公開シードでの抽選も行えます。
- **画面を探す**
  「はじめに」が各画面の役割を名前で示します。ヘルプは質問に同梱
  マニュアルの文で答え、過去の処理は履歴の画面から開き直せます。

フラグが付いた項目は、人の目で確かめたほうがよい箇所です。不正が
あると決まったわけではありません。篩は観察だけを行い、良し悪しの
判定はしません。

![メインウィンドウ（はじめに）](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/main-window-ja.png)

インストール:

```bash
pip install "sieve-tray[gui]" && sieve-tray-gui
```

ビルド済みの Windows / macOS アプリは
[最新のリリース](https://github.com/neguseatama/sieve-tray/releases/latest)
にあります。macOS で初回に開かないときは、ターミナルで次の 1 行を
実行してから開き直してください。

```bash
xattr -dr com.apple.quarantine /Applications/SieveTray.app
```

パスは、アプリを置いた場所に読み替えてください。

---

## ✍️ ノートを書く・見る

**ノートを書く**画面は、ノートのあるフォルダを選んで書けます。保存で
変わるのは本文だけで、文字コード・BOM・改行の種類は元のままです。
書いている間、ステータス行に文字数と大きさと目安のトークン数が出ます。

プレビューは、整形したノートをエディタの隣に出します。リンクの状態と
数式の描画がひと目でわかります。`[[` と打つとノート名の候補が出ます。
同梱テンプレートは 16 種あり、LaTeX 数式の 6 種が並びます。

プレビューは、` ```mermaid ` の囲みを図（フローチャート）の絵にして
出します。文字の色は画面の配色に合わせます。プレビューの幅より広い図は、
横にスクロールします。図の下の行から、描いていない行の一覧と、その図の
SVG の保存ができます。` ```chart ` の囲み（棒・折れ線・円）と、
円グラフ・ガントチャート・ER 図・状態遷移図・ジャーニー図・
4象限図・履歴図も同じ絵に出ます。`$…$` の数式は、
変換できる式をその文字（`α` など）で出します。挿入メニューで、囲みを
1 回の取り消しで入れられます（状態遷移図・グラフ・ガントチャート・ER図・
シーケンス図・マインドマップ・年表・クラス図・ジャーニー図・4象限図・
履歴図の
囲みも入れられます）。書き出しの「図を絵にして入れる」をオンにすると、
書き出される HTML や電子書籍に、描いた図が入ります（スライドは対応外です）。

ノートの先頭のメタデータ（プロパティ）は、**プロパティ欄**で型に
合わせた入力で編集できます。文字列・数値・真偽値・日付・リストを
1 行ずつ編集し、1 回の操作が取り消し 1 回ぶんになります。保存の前に、
プロパティの領域だけの差分も見られます。
**ノートを探す**は、フォルダのキーと値とタグを探す画面です。キーを
選ぶと値と該当ノートが出て、表記ゆれの印からその組と該当ノートを
出せます。選んだキー・値には一括の操作ができ、**予定を見る**で
ノートごとの差分と件数を確かめてから**適用**し、**元に戻す**で
戻せます。キーの説明・型・必須・選択肢は、**定義を編集**で
`.sieve-notes/properties.json` に書けます。探した条件は、
名前を付けて**保存した検索**に置けます。一覧の行を選ぶと該当する
ノートが出て、一括の操作の対象にも選べます。**ノートの表**は、
探した条件のノートを、列を選んだ表で出します。**書き出す...**で、
表を CSV・Markdown・HTML にも書けます。

**ノートを見る**画面は、同じフォルダを読み取り専用で観察します。
壊れたリンクは、ノート名と行とともに 1 件ずつ挙がります。タスクは
ノートごとに項目を数えます。ディスクには何も書きません。リンク図は
描く範囲を絞れます: 中心のノートと深さ（その周りのノート）、保存済み
の検索による絞り込み、タグやフォルダでの色分け（結果の脇に凡例）、
リンクのないノートの破線の印。

ノートは外へも出せます。**書き出し**は、ノートフォルダを 1 つのリンク
でつながった HTML サイトや電子書籍（EPUB）1 冊にします。各ページには、
そのページへのリンクを張ったノートの一覧（被リンク）や、近くのノート
だけを描いた小さなリンク図（深さ 1〜3）を載せられます。サイト全体を
描いたリンク図のページを 1 つ書いて、タグやフォルダで色分けすることも
できます。**スライド**
は、1 つのノートを、ブラウザで 1 ページずつ送れるスライドにします。
**添付**
は、ノートが使う画像と PDF を一覧にし、使われていないものと同じ中身の
ものも示します。**材料をつくる**は、ノートから AI へ渡す文章を記録
つきで組み立てます。**返答の裏取り**は、その記録で返答を読み返します。
**ブラウザで確認**は、開いているノートを MathML 描画の HTML で開き
ます。**試し実行**は、自分のコードの断片を、終わりに消える新しい一時
フォルダで 1 回だけ動かします。

![ノートを書く画面](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/editor-page-ja.png)

![プレビューを隣に出したノートを書く画面](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/editor-preview-ja.png)

![図のプレビューのあるノートを書く画面](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/editor-diagram-ja.png)

![プロパティ欄のあるノートを書く画面](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/editor-properties-ja.png)

![ノートを探すのプロパティ](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/explore-properties-page-ja.png)

![ノートを探すの保存した検索](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/explore-searches-page-ja.png)

![ノートを探すのノートの表](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/explore-tables-page-ja.png)

![ノートを見る画面](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/notes-page-ja.png)

詳しくは:

- [ノートを書く画面](https://github.com/neguseatama/sieve-tray/blob/main/docs/editor-page.md)
- [ノートを見る画面](https://github.com/neguseatama/sieve-tray/blob/main/docs/notes-page.md)
- [プロパティ](https://github.com/neguseatama/sieve-tray/blob/main/docs/properties.md)
- [図と数式](https://github.com/neguseatama/sieve-tray/blob/main/docs/diagrams-and-math.md)
- [ノートを探す画面](https://github.com/neguseatama/sieve-tray/blob/main/docs/explore-notes.md)
- [書き出しのページ](https://github.com/neguseatama/sieve-tray/blob/main/docs/export-page.md)
- [スライドのページ](https://github.com/neguseatama/sieve-tray/blob/main/docs/slides-page.md)
- [添付のページ](https://github.com/neguseatama/sieve-tray/blob/main/docs/attachments-page.md)
- [材料と返答の裏取り](https://github.com/neguseatama/sieve-tray/blob/main/docs/pack-page.md)

## 🚪 渡す前に確かめて隠す

**共有前の書き出し**は、フォルダを AI や人に渡せる形に整えます。見える
文章だけが外へ出て、個人情報は出現順の記号に置き換わります。共有用
フォルダの書き出し記録は、件数とチェックサムだけを載せます。
**書き出し記録を検証**が、その記録を読み返します。

**文書の確認**は、ファイルごとに隠れた文字と AI への指示文を調べます。
Excel ブックと PowerPoint プレゼンテーションも同じ枠で読めます。詳細
ダイアログは、隠れたシート・発表者ノート・セルのコメント・文書の
プロパティを、種類ごとの表で示します。

**提出物の比較**は、フォルダの提出物を互いに比べます。**文章の比較**
と**コードの比較**と**全称表現の検出**が、文章の言い換え、コードの
構造、根拠のない全称表現を、それぞれ受け持ちます。

**版の比較**は、文書の新旧 2 つの版を並べ、変わった文に種類を付けます。
Word（`.docx`）と ODT（`.odt`）のファイルも比べられ、取り出さなかった
要素は名前で出ます。数値や日付、肯定と否定の入れ替わりは、タグの
チップで数えます。確認済みにした文は、次の版の比較にも引き継がれ
ます。結果は、本文つきの JSON と、外部の読み込みなしの HTML
1 ファイルに保存できます。

**マスキング**は、テキストのフォルダ・PNG 画像・Word 文書を、1 つの
ルールのファイルで伏せ字にします。同じ値には、どのファイルでも同じ
記号が付きます。Word の処理は、除いたコメントと空にしたプロパティを
報告します。コメントとプロパティは、チェックを入れれば出力に
残せます。

**メタデータの除去**は、PDF・JPEG・PNG・Office ファイルのメタデータを
取り除きます。同じ文書の観察は、コマンドラインからも、コミットの前に
も動きます。

![Gate の実行と検証](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/gate-result-ja.png)

![詳細ダイアログの Office 観察](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/office-detail-ja.png)

![Word 文書のマスキング結果](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/docx-mask-ja.png)

![マスキングのページ](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/mask-page-ja.png)

![メタデータの除去](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/clean-page-ja.png)

![版の比較の実行](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/compare-versions-page-ja.png)

詳しくは:

- [この節の中身](https://github.com/neguseatama/sieve-tray/blob/main/docs/features.md)
- [記録の語彙](https://github.com/neguseatama/sieve-tray/blob/main/docs/receipt-reference.md)
- [メタデータの除去で変わるもの](https://github.com/neguseatama/sieve-tray/blob/main/docs/clean-metadata.md)
- [コマンドラインの点検](https://github.com/neguseatama/sieve-tray/blob/main/docs/check-cli.md)

## 🔗 表を匿名化して突き合わせる

**表の匿名化**は、表ファイル（CSV・JSON・XML、Excel ブックを含む）を
同梱エンジンに渡します。列を調査し、処理前後の単独レコード数を測定で
比べ、仮名化のキーファイルを生成します。指定した k が届かないとき、
変換は何も書かずに拒みます。最終確認は、表を出す前にエンジンの検証を
通します。

**外部の表との突き合わせ**は、外部の表が公開する表に合わせた列で、
公開した表の各行が何行の外部の行と一致するかを数えます。0 行・
1 行・2 行以上の一致の件数、
1 件一致の割合（千分率）、列を 1 つ除いたときの 1 件一致の行が
出ます。

**表の比較**は、2 つの CSV を指定したキーの列で突き合わせます。追加・
変更・削除・キー重複を報告します。

![表の匿名化のページ](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/anonymize-tab-ja.png)

![外部の表との突き合わせの結果](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/crowd-link-ja.png)

![表の比較](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/table-diff-page-ja.png)

詳しくは:

- [この節の中身](https://github.com/neguseatama/sieve-tray/blob/main/docs/features.md)
- [表の比較](https://github.com/neguseatama/sieve-tray/blob/main/docs/table-diff.md)

## 🧹 ファイルを整える

**名前の整理**は、1 つの規則（`{seq}`・`{stem}`・`{ext}`・`{hash8}`・
`{parent}`）で、新しい名前の予定を作ります。何かが書かれる前に、予定を
確認できます。適用にチェックを入れると、名前を変えたコピーができ、
元のファイルはそのまま残ります。

**テキストと JSON / CSV の整理**は、ファイルを UTF-8 のそろった改行に
整えます。文字コードは推測しません。

**PDF を整える**は、PDF の分割と結合と回転を行います。分割はページ
範囲ごとかページ数ごと、回転は選んだページの 90・180・270 度です。

**ページ画像と OCR** は、選んだ PDF のページを 1 枚ずつ PNG に
します。選んだページや画像の文字は、OS 標準の文字認識で読みます。

**ファイル一覧と照合コード**は、フォルダの中身をチェックサムつきの
一覧に書き出します。キーファイルを指定すると、キーを持つ人だけが
作れる照合コードが記録に付きます。受け取る側の検証が、一致を
確かめます。

**抽選・班分け**は、公開シードで名簿からくじと班を決めます。誰でも
同じ結果を再現できます。**応答分布を測る**は、集めた 1 単語回答を
読み、宣言した参照分布との距離を表で示します。

![キーファイルを指定したファイル一覧](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/manifest-page-ja.png)

![名前の予定](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/rename-plan-ja.png)

![PDF を整える](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/pdf-page-ja.png)

![テキストと JSON / CSV の整理](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/normalize-page-ja.png)

![抽選・班分け](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/draw-page-ja.png)

詳しくは:

- [この節の中身](https://github.com/neguseatama/sieve-tray/blob/main/docs/features.md)
- [名前の整理の手順](https://github.com/neguseatama/sieve-tray/blob/main/docs/rename-procedure.md)
- [整理の形式](https://github.com/neguseatama/sieve-tray/blob/main/docs/normalize-format.md)
- [manifest の形式](https://github.com/neguseatama/sieve-tray/blob/main/docs/manifest-format.md)
- [抽選の手順](https://github.com/neguseatama/sieve-tray/blob/main/docs/draw-procedure.md)
- [応答分布を測るページ](https://github.com/neguseatama/sieve-tray/blob/main/docs/probe-page.md)

## 🔎 画面を探す

「はじめに」は、各画面の役割を 1 文ずつ名前で示します。ファイルや
フォルダをドロップすると、それを受け付けられる画面の候補が挙がり、
選ぶと入力欄まで埋まります。

**ヘルプ**は、入力した質問に、同梱マニュアルの文そのままで答えます。
目的のカードはそのページへ直行します。答えの**この章を開く**は、
マニュアルのその節を開きます。

マニュアルのページは、各画面の章を、画面の言語のまま、オフラインで
読めます。過去の処理は**履歴**と**マスキング履歴**から開き直せます。

![質問に答えたヘルプのページ](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/help-page-ja.png)

詳しくは:

- [この節の中身](https://github.com/neguseatama/sieve-tray/blob/main/docs/features.md)

## 📦 インストール

### 方法1: ビルド済みアプリをダウンロード（推奨）

Python は要りません。[最新のリリース](https://github.com/neguseatama/sieve-tray/releases/latest)
から、プラットフォームのビルドをダウンロードしてください。
ダウンロードするファイルの名前はタグから決まります。`<version>` は
リリースの版です。

| プラットフォーム | ファイル |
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

インストールすると、HTML と PDF の不可視テキストを読む道具が一緒に
入ります。それは Sieve Lens の追加パッケージです。CSS 解析の
tinycss2 と cssselect2、PDF 読みの pypdf がその中身です。

GUI なしのコアだけ（CLI やスクリプト用）:

```bash
pip install -e .
```

## 🚀 はじめて起動するとき

[最新のリリース](https://github.com/neguseatama/sieve-tray/releases/latest)
からプラットフォームの zip をダウンロードし、展開して `SieveTray` を
実行します。

macOS ですぐに開かないときは、ターミナルで次の 1 行を実行してから
開き直してください。「unidentified developer」の注意も「破損している」
注意も、この 1 行で消えます。パスは、アプリを置いた場所に読み替えて
ください。

```bash
xattr -dr com.apple.quarantine /Applications/SieveTray.app
```

Windows は SmartScreen の注意を一度だけ出します。**詳細情報** →
**実行**を選ぶと、その後は普通に起動します。

リリースごとに、ダウンロードするファイルの隣に `SHA256SUMS.txt` の
一覧が付き、ビルドの
来歴も添えられます。`shasum -a 256 SieveTray-<version>-macos-arm64.zip`
（macOS / Linux）か、`certutil -hashfile SieveTray-<version>-windows.zip
SHA256`（Windows）で確かめてから、一覧と比べてください。

## 🔬 テスト

```bash
pip install -e . pytest
pytest -v
```

試験は push ごとに Linux・Windows・macOS で動きます。リリースの
workflow は、版のタグごとにデスクトップアプリを組みます。README の
スクリーンショットは、専用の撮影スクリプト
（`tools/make_screenshots.py`）が担います。試験は、書かれた画像の
集合だけを見ます。

## ⚠️ 既知の制限

1. **スキャンのコード比較は Python だけです。** コードの比較が対に
   するのは Python ファイルです。他の言語は、提出物の比較が共通の
   方法で比べます。
2. **文章の比較はプレーンテキストだけです。** `.txt` と `.md` が
   比較の対象です。Word や PDF などは、個別に調べるだけで、対には
   なりません。
3. **Sieve Referee の `reason` 文は日本語のみです。** 画面の言語に
   かかわらず、エンジンのしきい値は日本語に合わせて調整されています。
   詳細ダイアログに、その旨を表示します。
4. **配布ビルドは開発元の確認ができません。** Windows の SmartScreen
   と macOS の Gatekeeper が、初回起動で一度だけ注意を出します。
5. **フラグは候補を示すだけで、確かめられたものではありません。**
   どの信号も「人の目で確かめたほうがよい」ことを意味します。観察は
   エンジンが行い、判断は人が行います。
6. **マスキングの対象はテキストファイル・PNG 画像・Word 文書です。**
   PDF と JPEG のマスキングは、同梱エンジンの対象外です。
7. **全称表現の検出は日本語に合わせた調整です。** 等価な全称文でも、
   他の言語では発動しないことがあります。語彙は詳細ダイアログで
   確認できます。
8. **匿名化は宣言した準識別子に対してだけ効きます。** 宣言した列、
   達成した k、単独レコード数は、常に表示されます。指定した k が
   届かないとき、エンジンは出力を書きません。

## 🧩 Sieve シリーズ

Sieve は、依存関係ゼロのエンジン群です。決定論的な出力、通信なし、
完全に手元で動くという設計原則を共有します。各エンジンは 1 つの
リスクを観察または処理し、組み合わせて使えます。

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

観察からマスキングまでを 1 通りでつなげられます。Lens が人の目に
見えないものを見つけます。Redact が、それを記録とともに取り除きます。
その記録は「ほかは何も変わっていない」ことを証明します。

## 🎨 アプリケーションアイコン

<img src="assets/icon.png" width="96" alt="Application icon">

Design: [AURA_HYSTERICA](http://www.maroon.dti.ne.jp/clover-hp/)

## 📄 ライセンス

MIT License。詳しくは [LICENSE](https://github.com/neguseatama/sieve-tray/blob/main/LICENSE)
をご覧ください。

Copyright (c) 2026 Kai IWASAKI

## 👤 作者

* **Kai IWASAKI**
