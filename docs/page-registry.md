# ページの登録（PAGE_DEFS）

Sieve Tray 2.55.0。サイドバーの 40 行（ページ 33 + 見出し 7）は、
`sieve_tray_gui.py` のモジュール層にある **1 か所の登録表 `PAGE_DEFS`** だけで定義される。
サイドバーの行・「はじめに」のカード・`Ctrl/Cmd+1〜9`・`last_page` の復元・
ドロップの候補（純関数 `drop_candidates`）・**行のアイコン**は、すべてこの表から作られる。
画面ごとの対照表は存在しない。

2.55.0（記憶を図にする・パケット図とブロック図）：新しいページは加わらない。「セッションと記憶」に 5 つ目のタブ「図」が加わり、ノートを書く画面の挿入メニューに「パケット図」「ブロック図」が加わる。読み方は「セッションと記憶」の章と「図と数式」の章が運ぶ。

2.54.0（記憶の管理・タスクのテキスト・XY グラフ）：新しいページは加わらない。
「セッションと記憶」の引き継ぎに「履歴」が加わり、点検に「診断」、管理に
書き出し・取り込み・改名・削除・整理が加わる。ノートを見る画面のタスクの
タブに「かんばんのテキスト」「流れ図のテキスト」が加わり、ノートを書く
画面の挿入メニューに「XY グラフ」が加わる。読み方は「セッションと記憶」の
章と「ノートを見る」の章と「図と数式」の章が運ぶ。

2.53.0（セッションと記憶）：7 番目の群 `grp_memory`（AI の記憶）と、
そのページ `memory` が `grp_records` の末尾（`probe`）と `grp_history` の
間に 1 行ずつ足る（行 40・ページ 33）。`folder_input` も `file_exts` も
持たない（draw・history・manual と同じ発想：ページはドロップの候補に
入らない）。読み方は「セッションと記憶」の章（`manual/ja/memory.md`・
`manual/en/memory.md`）が運ぶ。

2.50.0（ノートを見る画面にカレンダーと期限の月）：新しいページは加わらない。
ノートを見る画面に 8 番目のタブ「カレンダー」と、タスクの「期限の月」が
加わる。読み方は `docs/notes-page.md` とノートを見るの章が運ぶ。

2.49.0（ジャーニー図・4 象限図）：新しいページは加わらない。ノートを
書く画面の挿入メニューに 2 つの囲み（ジャーニー図・4象限図）が
加わり、画面が 2 つの語彙の全語に名前を持つ。図と数式の章と
`docs/diagrams-and-math.md` が読み方を運ぶ。

2.48.0（サイトの書き出しに、被リンクと近傍グラフ）：新しいページは
加わらない。書き出しのページが広がる（各ページの被リンク、近傍の
リンク図と深さ、サイト全体のリンク図のページ、グラフの色分け、結果
の上の通知の名前）。読み方は `docs/export-page.md` と書き出しの章が
運ぶ。

2.47.0（リンク図を絞って見る）：新しいページは加わらない。ノートを
見る画面のリンク図のタブが広がる（中心のノートと深さ、保存済みの
検索による絞り込み、色分けと凡例、孤立ノートの印）。読み方は
`docs/notes-page.md` とノートを見るの章が運ぶ。

2.41.0（図と数式）：新しいページは加わらない。ノートを書く画面の
プレビューと書き出しの欄、書き出しのページ、スライドのページが
2.41.0 の機能を担い、図と数式の章（`manual/ja/diagrams_math.md`・
`manual/en/diagrams_math.md`。`page` を持たない独立の章）と
`docs/diagrams-and-math.md` が読み方を運ぶ。目的のカードは
`sieve_tray_help.py` の `HELP_INTENTS` の 2 行（`図を描きたい` /
`Draw a diagram`、`数式を書きたい` / `Write math`。どちらも `editor`
へ）。

2.42.0（図と数式の広がり）：新しいページは加わらない。ノートを書く
画面の挿入メニューに 4 つの囲み（状態遷移図・グラフ・ガントチャート・
ER図）が加わり、書き出しの結果の表と「ノートを見る」の点検の語が
広がる。図と数式の章と `docs/diagrams-and-math.md` が読み方を運ぶ
（実測の例は docs 側の節に置く）。

2.43.0（保存した検索）：新しいページは加わらない。「ノートを探す」
画面に 4 つ目の切り替え（保存した検索）が加わり、絞り込みの三つの
入口に保存のボタンが加わる。探す画面の章
（`manual/ja/explore_notes.md`・`manual/en/explore_notes.md`）と
`docs/explore-notes.md` が読み方を運ぶ。目的のカードは
`sieve_tray_help.py` の `HELP_INTENTS` の 2 行（`検索を保存したい` /
`save a search`、`同じ条件でまた探したい` / `saved searches`。
どちらも `explore_notes` へ）。

2.46.0（文書の入力・HTML の報告・クラス図）：新しいページは加わらない。
版の比較の画面の登録の行は従来どおり（`file_exts` は `.txt` と `.md` の
2 種。2.39.0 の試験がこの値を固定する。フォルダの行も従来どおり）。
画面の中の読み込みが広がる：ページ自身のファイルのボタン（選択の
フィルターは `.txt`・`.md`・Word の `.docx`・ODT の `.odt` の 4 種）と、
ページ自身のドロップが文書の 2 種を受け、実行は 4 種の入力とフォルダ
を読む。ノートを書く画面の挿入メニューに「クラス図」の 1 つの囲みが
加わる。図と数式の章と `docs/diagrams-and-math.md` が読み方を運ぶ
（実測の例は docs 側の節に置く）。

2.45.0（新しい図の言葉・挿入・キャンバス）：新しいページは加わらない。
ノートを書く画面の挿入メニューに 3 つの囲み（シーケンス図・
マインドマップ・年表）と「キャンバスの埋め込み」が加わり、プレビューは
`![[x.canvas]]` の埋め込み 1 つの段落をエンジンの `--diagrams` と同じ
扱いで図にする。ノートを見るの画面に 7 つ目の切り替え（キャンバス）が
加わる（vault の `.canvas` の一覧と、行の SVG）。図と数式の章と
`docs/diagrams-and-math.md` が読み方を運ぶ（実測の例は docs 側の節に
置く）。

## 各定義の欄

| 欄 | 意味 |
|---|---|
| `kind` | `"page"`（選べる行）または `"head"`（見出し。選べない・矢印キーで飛ばされる。アイコン欄を持たない） |
| `key` | 安定した識別子（`last_page` の保存値・テストのキー指定） |
| `icon` | ページ行のアイコン名。アイコン層（`sieve_tray_icons.py`）の語彙に 1 つずつ対応し、欠けがあればテストと既存の自己点検で赤になる |
| `name_key` / `tip_key` | i18n の表示名（`<key>_tab`）と 1 文のツールチップ（`<key>_tip`）のキー |
| `folder_input` / `folder_delivers` | フォルダのドロップに一致するか / そのとき入力欄に入るか（スキャン系 4 ページは `delivers` が偽＝開くだけ） |
| `file_exts` | ファイルのドロップに一致する拡張子。**エンジン側の定数の参照**（複製しない）。`None` は拡張子で内容を選ばないページ（rename・manifest）＝ファイルのドロップの候補から外れる。table_diff の `{".csv"}` は、エンジンの取り込み（`sieve_canon.run_table_diff`）が拡張子の定数を持たずカンマ区切り CSV を読むことの実物の写し。notes の `{".md"}` は同じ発想：`sieve_notes` は `.md` で終わるノートだけを読み、拡張子の定数を持たない（一致したファイルはページを開くだけ） |
| `file_delivers` | 一致したファイルが入力欄に入るか（crowd・mask・clean が真。mask の PNG は入力欄ではなく画像のマスキングの流れに入る） |

2.40.0（ノートを探すのページ）：`explore_notes` は「ノート」の群の
中、`notes` の後に 1 行足る（行 26・ページ 21）。フォルダのファイル・
プロパティ・タグを探す読み取り中心の画面で、プロパティの一括管理と
定義の編集を同じ画面に持つ。`folder_input` と `folder_delivers` は真、
`file_exts` は `{".md"}`（notes と同じ発想：一致したファイルは
ページを開くだけ）。行のアイコンはノートの紙と虫めがね
（`explore_notes`、アイコンの語彙に 1 つ加える）。「はじめに」の
「ノートを書く・見る」のカードに載り、目的のカードは
`sieve_tray_help.py` の `HELP_INTENTS` の 2 行（`ノートのプロパティを
編集したい` / `Edit the properties of a note` は `editor` へ、
`プロパティの表記ゆれを探したい` / `Find the spelling variants of a
property` は `explore_notes` へ）。章は `manual/ja/explore_notes.md`・
`manual/en/explore_notes.md` と、プロパティ全体の
`manual/ja/properties.md`・`manual/en/properties.md`（後者は `page`
を持たない独立の章）。

2.39.0（版の比較のページ）：`compare_versions` は「比べる・調べる」の群の
末尾、`table_diff` の後に 1 行足る（行 37・ページ 31）。旧の版と新の版
（.txt か .md のファイル、またはフォルダ）を並べ、変更の種類を
比較エンジン（Sieve Referee の diff）のタグで示す。フォルダのドロップは
ページの旧の版の入力欄に入り（`folder_delivers`、gate と同じ形）、
ファイルの拡張子はエンジンの diff レーンが読む `TEXT_EXTS` の写し
（一致したファイルはページを開くだけ。2 つの版はペアなので、欄は
ページ自身のボタンとドロップの処理で埋める）。行のアイコンは
2 つの版と矢印（`compare_versions`、アイコンの語彙に 1 つ加える）。
「はじめに」の「比べたい・調べたい」のカードに載り、目的のカードは
`sieve_tray_help.py` の `HELP_INTENTS` の 1 行（`文書の新旧を比べたい` /
`Compare two versions of a document`）。章は `manual/ja/compare_versions.md`・
`manual/en/compare_versions.md` の 2 枚（章の `page` は `compare_versions`）。

2.36.0（ヘルプのページ）：`help` はサイドバーの最後、`manual` の後に
1 行足る（行 36・ページ 30）。目的のカードと質問の入力欄で、
画面とマニュアルの節を探す読むだけの入口なので、
ドロップの欄は持たず、候補に現れない（`manual` と同じ形）。行のアイコンは
検索（`search`）を使う（語彙に新しい名前は加えない）。目的のカードの登録簿は
`sieve_tray_help.py` の `HELP_INTENTS`（id・日英の文言・移動先の `page`）の
1 か所で、質問の答えは同梱のマニュアルの節の本文そのままから出る
（純関数 `help_answers`）。章は `manual/ja/help.md`・`manual/en/help.md` の
2 枚（章の `page` は `help`）。「はじめに」のカードには載せない
（探すための入口は、このページ自身とクイックジャンプが担う）。

2.34.0（アイコンの統一とクイックジャンプ）：ページ行は `icon` 欄を
持ち、サイドバーの行の左にアイコンが載る。アイコンの定義は
`sieve_tray_icons.py` の 1 か所（名前 → 単色 SVG。`icon(name, size)`
が QIcon を作る）で、SVG はパッケージ内の文字列として同梱され、
外部の画像ファイルを読まない。アイコンの色は画面の文字色に追従し、
外観の切り替えの次の描画で変わる（サイドバーは固定の明るい帯なので
行の文字と同じ固定の色で描く）。ページ一覧とマニュアルの章・開いた
ノート・しおりから選ぶクイックジャンプ（`Ctrl/Cmd+K`）の候補も、
この表のページ行から作られる（純関数 `palette_rows`）。

2.32.0（マニュアルのページ）：`manual` は `grp_history` の見出しの下、
`sanitize_history` の後に 1 行足る（行 35・ページ 29）。読むだけの画面
なので、ドロップの欄は持たず、候補に現れない（`draw`・`history` と
同じ形）。章はパッケージの `manual/ja/*.md` に 1 ファイルずつ載り、
wheel では package data、凍結ビルドでは `--add-data` で入る。
各画面には `?` の導線があり、押すとこのページが開いてその画面の章が
選ばれる。「はじめに」のカードには載せない（読むだけの入口は、各画面
の `?` とこのページ自身が担う）。

2.30.0（試し実行ページ）：`scratch` は `grp_notes` の見出しの下、
`attachments` の後に 1 行足る（行 33・ページ 27）。実行の材料は
ページ自身のコード欄だけ（ノートからの導線は、その欄を埋めるだけ）
なので、ドロップの欄は持たず、候補に現れない（`draw`・`history` と
同じ形）。「はじめに」のカード `start_card_notes` は `scratch` を
`attachments` の後に載せる。

2.31.0（ページ画像と OCR のページ）：`ocr` は `grp_tidy` の見出しの下、
`pdf` の後に 1 行足る（行 34・ページ 28）。`folder_input` は偽
（2 つの操作は選んだ PDF か画像のファイルそのものを読むので、フォルダの
ドロップには一致しない）。`file_exts` は `{".pdf", ".png", ".jpg",
".jpeg"}` — 拡張子は `OCR_FILE_EXTS` という ocr モジュール自身の定数に乗る
（PDF はページ画像にも文字にするにも読まれ、PNG・JPEG は文字にするで
読まれる）。`file_delivers` は偽（pdf・probe と同じ発想：一致した
ファイルはページを開くだけ。ページの入力欄は、ページ専用の
「ファイルを選ぶ」ボタンで埋める）。「はじめに」のカード
`start_card_tidy` は `ocr` を `pdf` の後に載せる。

2.29.0（PDF を整えるページ）：`pdf` は `grp_tidy` の見出しの下、
`normalize` の後に 1 行足る（行 32・ページ 26）。`folder_input` は偽
（3 つの操作は選んだ PDF ファイルそのものを読むので、フォルダの
ドロップには一致しない）。`file_exts` は `{".pdf"}` — 拡張子は
`PDF_FILE_EXTS` という pdf モジュール自身の定数に乗る。
`file_delivers` は偽（notes・pack・export_site と同じ発想：一致した
ファイルはページを開くだけ。ページの入力欄は、ページ専用の
「PDF を選ぶ」ボタンで埋める）。「はじめに」のカード
`start_card_tidy` は `pdf` を `normalize` の後に載せる。

2.22.0（Probe のページ）：`probe` は `grp_records` の見出しの下、
`draw` の後に 1 行足る（行 31・ページ 25）。`folder_input` は偽
（観測ファイルと参照ファイルはフォルダではなくファイルそのものなので、
フォルダのドロップには一致しない）。`file_exts` は `{".json"}` —
観測ファイルは JSON ファイルで、エンジン側に拡張子の定数はない
（table_diff の発想：登録する型は、ファイルが実際にそうであるもの）。
`file_delivers` は偽（notes・pack・export_site と同じ発想：一致した
ファイルはページを開くだけ。ページの入力欄は、ページ専用の
「ファイルを選ぶ」ボタンで埋める）。「はじめに」のカード
`start_card_records` は `probe` を `draw` の後に載せる。

2.14.0（添付のページ）：`attachments` は `grp_notes` の見出しの下、
`export_site` の後に 1 行足る（行 29・ページ 23）。`folder_input` と
`folder_delivers` は真（フォルダを落とすと、そのフォルダがこのページ専用の
入力欄に入る。書き出しのページの入力欄とは共有しない）。`file_exts` は
`{".md"}`、`file_delivers` は偽（notes・pack・export_site と同じ発想：
一致したファイルはページを開くだけ）。「はじめに」のカード
`start_card_notes` は `attachments` を `export_site` の後に載せる。

2.13.0（書き出しのページ）：`export_site` は `grp_notes` の見出しの下、
`reply_check` の後に 1 行足る（行 28・ページ 22）。`folder_input` と
`folder_delivers` は真（フォルダを落とすと、そのフォルダがこのページ専用の
入力欄に入る。材料のページの入力欄とは共有しない）。`file_exts` は
`{".md"}`、`file_delivers` は偽（notes・pack と同じ発想：一致したファイルは
ページを開くだけ）。「はじめに」のカード `start_card_notes` は
`export_site` を `reply_check` の後に載せる。

2.16.0（スライドのページ）：`slides` は `grp_notes` の見出しの下、
`export_site` の後に 1 行足る。`folder_input` と `folder_delivers` は真
（フォルダを落とすと、そのフォルダがこのページ専用の入力欄に入る）。
`file_exts` は `{".md"}`、`file_delivers` は真（一致した .md ファイルは
ノートの入力欄に入る。ノート 1 つの選択）。「はじめに」のカード
`start_card_notes` は `slides` を `export_site` の後に載せる。

2.11.0（材料のページ）：`pack` は `grp_notes` の見出しの下、`notes` の
後に 1 行足る（行 26・ページ 20）。`folder_input` と `folder_delivers`
は真（フォルダを落とすと、そのフォルダがこのページ専用の
入力欄に入る。ノートの観察の入力欄とは共有しない）。`file_exts` は
`{".md"}`、`file_delivers` は偽（notes と同じ発想：一致したファイルは
ページを開くだけ）。返答の裏取り（`reply_check`）はさらにその後に
1 行足る（行 27・ページ 21）。receipt と vault は材料のページの
直前の作成から受け取るので、ドロップの欄を持たず、候補には
現れない。「はじめに」のカード `start_card_notes` は `pack` と
`reply_check` を `notes` の後に載せる。

2.9.0（マスキングのページ）：`mask` は `grp_before_ai` の見出しの下、
`crowd` の次・`doc` の前に 1 行足る（行 25・ページ 19）。`folder_input` と
`folder_delivers` は真（フォルダを落とすと、そのフォルダがこのページ専用の
入力欄に入る。スキャンのページの入力欄とは共有しない）。`file_exts` は
`{".png"}`、`file_delivers` も真（PNG を落とすと画像のマスキングに入る）。
「はじめに」のカード `start_card_before_ai` は `mask` を `crowd` と `doc` の
間に載せる。上段の操作行にあったサニタイズの 2 つのボタンはこのページへ
移り、操作行からは外れる（入口が二重にならないように）。

2.8.2（ノートを書く画面）：`editor` は `grp_notes` の見出しの下、`notes` の前に
1 行足る（行 24・ページ 18）。`folder_input` と `folder_delivers` は真（フォルダを
落とすと、そのフォルダを開く）。`file_exts` は `{".md"}` — `notes` と同じ発想：
`sieve_notes` は `.md` で終わるノートだけを読み、拡張子の定数を持たない。
「はじめに」のカード `start_card_notes` は `editor` を `notes` の前に載せる。

`start`・`draw`（名簿は補助欄）・`history`・`sanitize_history` はドロップの欄を持たず、
候補には現れない。

## ページを足すときの手順

1. `sieve_tray_i18n.py` に `<key>_tab` と `<key>_tip`（日英）を足す。
2. ページのウィジェットを `MainWindow.__init__` で作り、
   `self._register_page(key, widget)` で登録する（作る順序は自由）。
3. `PAGE_DEFS` の目的の位置に定義を 1 行足す（順序＝サイドバーの順序）。
   ドロップを受け付けるなら `folder_input` / `file_exts` / 各 `delivers` を
   エンジンの定数への参照で埋める。
4. 「はじめに」のカードに載せるなら、`START_CARDS` の該当カードの
   タプルに `key` を加える（カードを出さないページはそのままでよい）。
5. テストは必ずキー指定で書く（行番号で指定しない）。
