# 図と数式（`docs/diagrams-and-math.md`）

Sieve Tray 2.52.0。この文書は、ノートのプレビューと書き出しにおける
mermaid の図（フローチャート・円グラフ・ガントチャート・ER 図・
状態遷移図・シーケンス図・マインドマップ・年表。2.45.0 で 3 つ、
クラス図。2.46.0 で 1 つ、ジャーニー図・4 象限図。2.49.0 で
2 つ、履歴図。2.51.0 で 1 つ、かんばん・流れ図。2.52.0 で
2 つ加わる）と
グラフの囲み（` ```chart `。棒・折れ線・円）、`![[x.canvas]]` の
埋め込み（2.45.0）、LaTeX の
数式の扱い、画面の語とエンジン（Sieve Notes）の語の対応、実測の例を
定める。実測の例は最後の節に置く。

---

## 1. 流れと保持の規則

- 図のコード（` ```mermaid ` の囲みの中身）と数式の LaTeX（`$…$`・
  `$$…$$` の中身）は、ノートの本文のまま保持される。プレビューも
  書き出しも、ノートの `.md` を書き換えない。図は、表示するときと
  書き出すときに、エンジンの描画で作る。
- プレビューの図は、エンジンの `render_mermaid` か `render_chart`
  （2.42.0。` ```chart ` の囲み）が返した SVG で、
  `currentColor` をそのときのプレビューの文字の色（ライト `#22262b` ／
  ダーク `#d7dde5`）の 16 進の文字列に置き換えてから画像にする。
  配色を切り替えると、図は描き直す。画像の代替文は、SVG の
  `aria-label` そのもの（2.42.0。フローチャートの「ノード N、線 N の図」、
  ガントの「ガントチャート」、ER 図の「ER図」、円グラフとグラフの
  「棒グラフ」「折れ線グラフ」「円グラフ」（＋見出し）。エンジンの
  固定文のとおり）。
- 画像の大きさは、SVG の `width` と `height` を画面の倍率
  （`devicePixelRatio`）で通した値。プレビューの幅より広い図は、
  横にスクロールする（拡大縮小はしない）。
- プレビューの数式は、エンジンの `latex_to_unicode` が `converted` を
  返す式をその文字で出し、`not_converted` の式は従来どおりの表示
  （エンジンの MathML、出せない式は原文）。`latex_to_mathml` が
  `not_rendered` の式があるとき、プレビューの下に注記が 1 行出る。
  一覧は図と同じ作法で、式の本文は一覧に出ない。
- 書き出しの「図を絵にして入れる」（HTML・サイト・電子書籍の行。
  既定オン。設定に保存）は、エンジンの `--diagrams` と同じ動作。
  オフのときは、この項目を書き出しに渡さず、出力は 2.40.0 と
  バイト一致する。スライドの行では、この項目は無効で、理由を
  1 行出す（エンジンのスライドの書き出しが図に対応していないため）。
- 書き出しの結果の表には、描けなかった図の件数が種類の呼び名つきで
  出る（書き出したノートだけを数える。表の出所はエンジンの
  `diagnose` の所見と、書き出しの戻り値自身）。数式の件数は、
  MathML 描画を選んだときの式の行に載る。
- プレビューは、`![[x.canvas]]` の埋め込みのうち、埋め込み 1 つだけの
  段落を、エンジンの `--diagrams` と同じ扱いで図にする（2.45.0）。
  図は vault のキャンバス（Sieve Notes の `canvas` の描画）で、
  `currentColor` はほかの図と同じ文字の色に置き換わる。描画が誤りの
  語を返したときと、埋め込みが長い段落に混ざるときは、ファイル名の
  表示のまま残る（エンジンの扱いどおり）。描けた図の下には、
  見つからないファイルがあるとき、エンジンの固定文
  （「見つからないファイル N 件」）が 1 行出る。図の番号は、囲みの
  図と同じ 1 つの並びで数える。原本の `.canvas` は 1 バイトも
  変えない（読むだけ）。

## 2. 図の語彙（閉じた集合）

エンジンの通知の語（`MERMAID_NOTICE_WORDS`）と、画面の呼び名：

| エンジンの語 | 画面の呼び名（ja） |
|---|---|
| `unsupported_subgraph` | グループ（subgraph）は枠なしで描きました |
| `unsupported_style` | 色や形の指定は使っていません |
| `unsupported_click` | クリックの指定は使っていません |
| `unsupported_shape` | 対応していない形は四角にしました |
| `unsupported_link_type` | 対応していない線は実線の矢印にしました |
| `unsupported_directive` | 設定の行は使っていません |
| `unsupported_label_markup` | ラベルのタグは文字のままです |
| `self_loop_skipped` | 自分自身へ戻る線は描いていません |

エンジンの誤りの語（`MERMAID_ERROR_WORDS`）と、画面の呼び名：

| エンジンの語 | 画面の呼び名（ja） |
|---|---|
| `missing_header` | 先頭に図の種類（flowchart など）がありません |
| `bad_direction` | 向きの指定が正しくありません |
| `unclosed_label` | 括弧が閉じていません |
| `bad_edge` | 線の書き方が正しくありません |
| `bad_node` | ノードの名前が正しくありません |
| `too_large` | 図が大きすぎます |
| `unsupported_diagram_type` | この種類の図には対応していません |

対応している書き方は、`flowchart` と `graph`、`pie`、`gantt`、
`erDiagram`、`stateDiagram-v2`、`sequenceDiagram`、`mindmap`、
`timeline`、`classDiagram`、`journey`、`quadrantChart`、`gitGraph`
の 13 の
書き方（2.42.0 までは 6 つ。
0.30.0 から `pie`、0.31.0 から `gantt`・`erDiagram`・
`stateDiagram-v2`、0.34.0 から `sequenceDiagram`・`mindmap`・
`timeline`、0.36.0 から `classDiagram`、0.39.0 から `journey`・
`quadrantChart`、0.42.0 から `gitGraph`）。クラス図では、`note`・
`namespace`・`direction`・`click`・`cssClass`・`title` で始まる行は
描かない（通知 `unsupported_syntax`）。ジャーニー図と 4 象限図と
履歴図では、
描かない行は同じ通知 `unsupported_syntax` が出る。グラフは ` ```chart ` の囲み（`type` は `bar`・
`line`・`pie`）。対応外の形は
四角に、対応外の線は実線の矢印に、グループは枠なしで描く。色・形・
クリック・設定の行・ラベルのタグは使わない。対応していないキーは
使わない（注記の行が出る）。通知の語が 1 つでも
ある図は描ける（絵の下に「N 行は描いていません」の 1 行。押すと
種類の呼び名とノートの行番号の一覧が出る。行へ移動できる）。誤りの
語がある図は描けない（コード表示の下に「この図は描けません：〈理由の
呼び名〉（N 行目）」）。プレビューは、mermaid の囲みとグラフの囲みを
ノートの並びどおりに 1 つの番号で数える（2.42.0）。

エンジンのガントの誤りの語（`GANTT_ERROR_WORDS`。通知は
`GANTT_NOTICE_WORDS`）と、画面の呼び名：

| エンジンの語 | 画面の呼び名（ja） |
|---|---|
| `missing_header` | 先頭に図の種類（flowchart など）がありません |
| `unsupported_date_format` | この日付の形式には対応していません |
| `bad_task` | 課題の行の書き方が正しくありません |
| `bad_date` | 日付の書き方が正しくありません |
| `bad_duration` | 期間の書き方が正しくありません |
| `unknown_id` | ない番号（id）を指しています |
| `duplicate_id` | 同じ番号（id）が 2 つあります |
| `no_tasks` | 課題が 1 つもありません |
| `too_large` | 図が大きすぎます |
| 通知 `unsupported_tag` | タグの指定は使っていません |

エンジンの ER 図の誤りの語（`ER_ERROR_WORDS`。通知は
`ER_NOTICE_WORDS`）と、画面の呼び名：

| エンジンの語 | 画面の呼び名（ja） |
|---|---|
| `missing_header` | 先頭に図の種類（flowchart など）がありません |
| `bad_direction` | 向きの指定が正しくありません |
| `bad_entity` | 実体の名前の書き方が正しくありません |
| `bad_relation` | 関係の行の書き方が正しくありません |
| `bad_cardinality` | 対応の記号の書き方が正しくありません |
| `unclosed_block` | 属性のブロックが閉じていません |
| `bad_attribute` | 属性の行の書き方が正しくありません |
| `too_large` | 図が大きすぎます |
| 通知 `unsupported_attribute_comment` | 属性のコメントは使っていません |

エンジンのグラフの誤りの語（`CHART_ERROR_WORDS`。通知は
`CHART_NOTICE_WORDS`）と、画面の呼び名：

| エンジンの語 | 画面の呼び名（ja） |
|---|---|
| `missing_type` | 最初の行にグラフの種類がありません |
| `bad_type` | グラフの種類の書き方が正しくありません |
| `missing_labels` | ラベルの行がありません |
| `missing_values` | 値の行がありません |
| `length_mismatch` | ラベルと値の数が合っていません |
| `bad_number` | 数値の書き方が正しくありません |
| `bad_value` | 円グラフの値が正しくありません |
| `bad_line` | 行の書き方が正しくありません |
| `unclosed_list` | 角括弧が閉じていません |
| `mixed_values_and_series` | values と series の行はいっしょに使えません |
| `too_large` | 図が大きすぎます |
| 通知 `unsupported_key` | 対応していないキーは使っていません |
| 通知 `duplicate_key` | 同じキーが 2 回あります。後の値を使います |

エンジンのシーケンス図の誤りの語（`SEQUENCE_ERROR_WORDS`。通知は
`SEQUENCE_NOTICE_WORDS`）と、画面の呼び名：

| エンジンの語 | 画面の呼び名（ja） |
|---|---|
| `missing_header` | 先頭に図の種類（flowchart など）がありません |
| `bad_participant` | 参加者の行の書き方が正しくありません |
| `bad_message` | メッセージの行の書き方が正しくありません |
| `too_large` | 図が大きすぎます |
| 通知 `unsupported_arrow` | 対応していない矢印は実線の矢印で描きました |
| 通知 `unsupported_subgraph` | グループ（subgraph）は枠なしで描きました |
| 通知 `unsupported_directive` | 設定の行は使っていません |
| 通知 `unsupported_style` | 色や形の指定は使っていません |
| 通知 `self_loop_skipped` | 自分自身へ戻る線は描いていません |

エンジンのマインドマップの誤りの語（`MINDMAP_ERROR_WORDS`。通知は
`MINDMAP_NOTICE_WORDS`）と、画面の呼び名：

| エンジンの語 | 画面の呼び名（ja） |
|---|---|
| `missing_header` | 先頭に図の種類（flowchart など）がありません |
| `bad_indent` | 行の字下げが正しくありません |
| `multiple_roots` | 根（root）が 2 つ以上あります |
| `bad_node` | ノードの名前が正しくありません |
| `too_large` | 図が大きすぎます |
| 通知 `unsupported_shape` | 対応していない形は四角にしました |
| 通知 `unsupported_style` | 色や形の指定は使っていません |
| 通知 `unsupported_directive` | 設定の行は使っていません |

エンジンの年表の誤りの語（`TIMELINE_ERROR_WORDS`。通知は
`TIMELINE_NOTICE_WORDS`）と、画面の呼び名：

| エンジンの語 | 画面の呼び名（ja） |
|---|---|
| `missing_header` | 先頭に図の種類（flowchart など）がありません |
| `bad_period` | 時期の行の書き方が正しくありません |
| `bad_event` | 出来事の行の書き方が正しくありません |
| `bad_section` | 節の行の書き方が正しくありません |
| `too_large` | 図が大きすぎます |
| 通知 `unsupported_directive` | 設定の行は使っていません |
| 通知 `unsupported_style` | 色や形の指定は使っていません |

エンジンのキャンバスの誤りの語（`CANVAS_ERROR_WORDS`。通知は
`CANVAS_NOTICE_WORDS`）と、画面の呼び名（一覧の状態の列と、行の
プレビューと、埋め込みの扱いで使う）：

| エンジンの語 | 画面の呼び名（ja） |
|---|---|
| `bad_json` | キャンバスのファイルが読めません |
| `bad_schema` | キャンバスの形が正しくありません |
| `bad_node` | ノードの名前が正しくありません |
| `duplicate_id` | 同じ番号（id）が 2 つあります |
| `bad_edge` | 線の書き方が正しくありません |
| `unknown_node` | ないノード（id）を指しています |
| `bad_color` | 色の指定がキャンバスの色にありません |
| `no_nodes` | ノードが 1 つもありません |
| `too_large` | 図が大きすぎます |
| 通知 `file_missing` | ノードが指すファイルがフォルダにありません |

エンジンのクラス図の誤りの語（`CLASS_ERROR_WORDS`。通知は
`CLASS_NOTICE_WORDS`。2.46.0 から）と、画面の呼び名：

| エンジンの語 | 画面の呼び名（ja） |
|---|---|
| `missing_header` | 先頭に図の種類（flowchart など）がありません |
| `unsupported_diagram_type` | この種類の図には対応していません |
| `class_none` | クラスが 1 つもありません |
| `bad_relation` | 関係の行の書き方が正しくありません |
| `bad_member` | メンバーの行の書き方が正しくありません |
| `too_large` | 図が大きすぎます |
| 通知 `unsupported_syntax` | 描かないクラスの行は使っていません |

エンジンのジャーニー図の誤りの語（`JOURNEY_ERROR_WORDS`。通知は
`JOURNEY_NOTICE_WORDS`。2.49.0 から）と、画面の呼び名：

| エンジンの語 | 画面の呼び名（ja） |
|---|---|
| `missing_header` | 先頭に図の種類（flowchart など）がありません |
| `unsupported_diagram_type` | この種類の図には対応していません |
| `journey_none` | ジャーニーの課題が 1 つもありません |
| `bad_task` | 課題の行の書き方が正しくありません |
| `bad_score` | 課題の点数が正しくありません |
| `too_large` | 図が大きすぎます |
| 通知 `unsupported_syntax` | 描かないクラスの行は使っていません |

エンジンの 4 象限図の誤りの語（`QUADRANT_ERROR_WORDS`。通知は
`QUADRANT_NOTICE_WORDS`。2.49.0 から）と、画面の呼び名：

| エンジンの語 | 画面の呼び名（ja） |
|---|---|
| `missing_header` | 先頭に図の種類（flowchart など）がありません |
| `unsupported_diagram_type` | この種類の図には対応していません |
| `chart_none` | 点が 1 つもありません |
| `bad_axis` | 軸の行の形が読めません |
| `bad_point` | 点の行の書き方が正しくありません |
| `point_out_of_range` | 点の位置が範囲の外です |
| `too_large` | 図が大きすぎます |
| 通知 `unsupported_syntax` | 描かないクラスの行は使っていません |

エンジンの履歴図の誤りの語（`GIT_ERROR_WORDS`。通知は
`GIT_NOTICE_WORDS`。0.42.0 から）と、画面の呼び名：

| エンジンの語 | 画面の呼び名（ja） |
|---|---|
| `git_none` | コミットが 1 つもありません |
| `bad_command` | コマンドの行の書き方が正しくありません |
| `bad_commit` | コミットの行の書き方が正しくありません |
| `unknown_branch` | ないブランチを指しています |
| `duplicate_branch` | 同じ名前のブランチが2 回あります |
| `merge_self` | 自分自身をマージしようとしています |
| `too_large` | 図が大きすぎます |
| 通知 `unsupported_syntax` | 描かないクラスの行は使っていません |

## 3. 数式の語彙（閉じた集合）

エンジンの理由の語と、画面の呼び名：

| エンジンの語 | 画面の呼び名（ja） |
|---|---|
| `unsupported_command` | 対応していないコマンド（＋コマンド名） |
| `unsupported_environment` | 対応していない環境（＋名前） |
| `unbalanced` | 括弧が閉じていません |
| `macro_recursion` | マクロが自分自身を呼んでいます |
| `empty` | 式が空です |

数式のプレビューの流れ：`latex_to_unicode` が `converted` の式は
その文字で出す。`not_converted` の式は、MathML 描画のチェックが
オンのときは `latex_to_mathml` が `rendered` の形で出し、そうで
なければ原文のまま出す。書き出しでは、`latex_to_mathml` が
`not_rendered` の式がコードのまま出る（件数は書き出しの戻り値の
`math` の内訳に載る）。

## 4. 実測の例

エンジン（Sieve Notes 0.31.0）の実測値。文書から読み戻すテストが
確かめる:

- 図 1（`flowchart LR`、`A[Start] --> B{Ok?}` ／ `B -->|yes| C(Done)` ／
  `B -->|no| D[Retry]` ／ `D --> A`）: SVG の大きさは
  `width="360.0"`・`height="144.0"`（倍率 1 で 360×144、倍率 2 で
  720×288）。ノード 4・線 4・ラベル 2。通知 0。
- 図 2（`graph TD`、`A --> B` ／ `subgraph S` ／ `B --> C` ／ `end` ／
  `style A fill:#f00`）: ノード 3・線 2。通知は
  `unsupported_subgraph`（ブロック内 3 行目）と `unsupported_style`
  （6 行目）。ノートの 3 行目から囲みを書くと、ノート内の行番号は
  6 行目と 9 行目で、プレビューの注記は「2 行は描いていません」
  （語はエンジンの固定文）。
- 誤りの例: `A -->` は `bad_edge`（2 行目）。先頭行のない
  `A --> B` は `missing_header`。`classDiagram` は
  `unsupported_diagram_type`（シーケンス図・マインドマップ・年表は
  0.34.0 から、クラス図は 0.36.0 から描けます）。ガントの `99q` は `bad_duration`、
  ER 図の `||--x` は `bad_relation`、状態遷移図の `[*] -->` は
  `bad_edge`（いずれも 2.42.0 の実測）。グラフの `labels: [a, b]` と
  `values: [1]` は `length_mismatch`、`colour:` は
  通知 `unsupported_key`。キャンバスの `{` は `bad_json`、
  どのファイルも答えない `file` ノードは通知 `file_missing`。
- 2.42.0 の図の実測（倍率 1。大きさは SVG のタグの値）:
  状態遷移図（`[*] --> Draft` ／ `Draft --> Done : 完了` ／
  `Done --> [*]`）は 88.0×356.0 で「ノード 4、線 3 の図」。ガント
  （表題「計画」・区画 1・課題 2）は 252.0×128.0 で
  「ガントチャート 計画」。ER 図（`CUSTOMER ||--o{ ORDER : places`）は
  256.0×48.0 で「ER図」。円グラフ（mermaid、表題 X・3 切れ）は
  288.0×196.0 で「円グラフ X」。グラフの棒（ラベル 3・表題なし）は
  208.0×236.0 で「棒グラフ」、折れ線（表題「件数」）は
  208.0×256.0 で「折れ線グラフ 件数」、円（表題なし）は
  288.0×176.0 で「円グラフ」。チャートと mermaid が混ざるノートは、
  図の番号をノートの並びで 1 つに数える（chart を 3 行目、
  状態遷移図を 9 行目、フローチャートを 16 行目に置くと、
  `preview-diagram-1`・`-2`・`-3`）。
- 書き出しの件数（2.42.0）: 誤りの図が mermaid 側 1 つ
  （`bad_edge`）とガント側 1 つ（`bad_duration`）、グラフ側 1 つ
  （`length_mismatch`）の本棚は、結果の表に「描けなかった図 3」の
  総数の行と、`bad_edge` → `bad_duration` → `length_mismatch` の順
  （mermaid の語 → ガントの語 → ER の語 → グラフの語。同じ語は
  1 行）で出る。
- 数式: `\alpha+\beta` は Unicode `α+β`（`converted`）。
  `\frac{a+b}{c}` は `not_converted`（従来どおりの表示）。
  `\color{red}{x}` は `not_rendered`（理由 `unsupported_command`、
  コマンド `color`）で、プレビューの注記に出る。
- 色: `currentColor` を `#202020` に置き換えた SVG には
  `currentColor` が残らず、`#202020` が現れる。
- 2.46.0 のクラス図の実測（Sieve Notes 0.36.0）: 挿入メニューの
  クラス図の囲みの本文（`classDiagram` ／ `class Animal {` ／
  `+name` ／ `+speak()` ／ `}` ／ `class Dog` ／ `Animal <|-- Dog`）は、
  日英のどちらでも誤り 0・通知 0・クラス 2・関係 1（エンジンの
  `render_mermaid` の戻り値）。プレビューはこの囲みを図に描く
  （SVG の縦横と `aria-label` の「クラス図」を戻り値から読む）。
  画面はクラス図の誤りの語 6 つ（`missing_header`・
  `unsupported_diagram_type`・`class_none`・`bad_relation`・
  `bad_member`・`too_large`）と通知の語 1 つ
  （`unsupported_syntax`）に名前を持つ（ja・en）。
- 2.49.0 のジャーニー図・4 象限図の実測（Sieve Notes 0.39.0）:
  挿入メニューのジャーニー図の囲みの本文（`journey` ／ `title 一日` ／
  `section 朝` ／ `起きる: 3: 私` ／ `食べる: 5: 私, 猫`）は、日英の
  どちらでも誤り 0・通知 0・区画 1・課題 2・人 2、4 象限図の囲みの
  本文（`quadrantChart` ／ `title 優先度` ／ `x-axis 低 --> 高` ／
  `y-axis 低 --> 高` ／ 象限の名前 4 つ ／ 点 2 つ）は、誤り 0・
  通知 0・点 2・象限 4（エンジンの `render_mermaid` の戻り値）。
  プレビューは両方の囲みを図に描く（代替文は SVG の
  `aria-label` そのもの。ジャーニー図は「ユーザージャーニー 一日」
  （en の本文では "User journey A day"）、4 象限図は
  「4象限図 優先度」（en では "Quadrant chart 優先度"））。
  画面は 2 つの語彙の全語に名前を持つ（ja・en。上の表のとおり）。
  誤りの例: 課題のない `journey` は `journey_none`（1 行目）、
  `journey` ／ `section 朝` ／ `起きる: abc: 私` の読めない点数は
  `bad_score`（3 行目）、`quadrantChart` の後ろのない `x-axis` の行は
  `bad_axis`（2 行目）、両軸の 4 象限図の `タスクA: [1.5, 0.6]` は
  `point_out_of_range`（5 行目）。
- 2.51.0 の履歴図の実測（Sieve Notes 0.42.0）: 挿入メニューの履歴図の
  囲みの本文（`gitGraph` ／ `commit id: "初期"` ／ `branch develop` ／
  `checkout develop` ／ `commit` ／ `checkout main` ／
  `merge develop`）は、日英のどちらでも誤り 0・通知 0・コミット 3・
  ブランチ 2・マージ 1・タグ 0（エンジンの `render_mermaid` の
  戻り値）。プレビューはこの囲みを図に描く。
  誤りの例: `gitGraph` だけの囲みは `git_none`、
  `checkout gone` のないブランチは `unknown_branch`、
  同じ名前のブランチは `duplicate_branch`、自分自身へのマージは
  `merge_self`、`commit extra` の行は `bad_commit`、
  `pull origin main` のコマンドの行は `bad_command`。
  画面は履歴図の誤りの語 7 つ（上の表のとおり）と通知の語 1 つに
  名前を持つ（ja・en）。
- 2.45.0 のキャンバスの実測（Sieve Notes 0.35.0。`c.canvas`＋
  `a.md`＋`host.md`。倍率 1）: 一覧は 1 件で、行は
  `nodes=3 edges=1 files=2 missing=1 status=ok`（Sieve Notes の
  `canvases`）。行の SVG は 576.0×276.0 で、通知は `file_missing`
  1 つ（Sieve Notes の `canvas`）。`host.md` の `![[c.canvas]]` の
  段落はプレビューで `preview-diagram-2` の図になり（囲みの図が
  `preview-diagram-1`）、長い段落に混ざった埋め込みはファイル名の
  表示のまま残る。
- 図を 2 つ以上含むノートの電子書籍は、1 つの章の中で矢印の ID が
  重複しない（エンジンが文書ごとに番号を振る: `arrow-1`,
  `arrow-2`, ...）。`--diagrams` を外した書き出しは、2.40.0 と
  バイト一致する。
- 履歴（sqlite）に、図のコードと式の本文は入らない（文字列検索で
  確かめる）。

## 5. 主張の範囲

「図と数式」は、エンジンの描画と変換の戻り値を画面と書き出しにそのまま
出すことだけを示す。描けなかった図や式を直す案内は出さない（理由の
呼び名と行番号だけを出す）。対応していない図の種類は、
エンジンが対応してから加わる。画面が
自前で語を足すことはなく、エンジンの閉じた語彙の外に出ない
（不足は構造試験で赤になる）。キャンバスの一覧とプレビューは、
原本の `.canvas` を 1 バイトも変えない（読むだけ）。
