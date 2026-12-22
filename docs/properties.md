# プロパティ（`docs/properties.md`）

Sieve Tray 2.40.0。この文書は、ノートの先頭のメタデータ
（frontmatter・プロパティ）を扱う 3 つの面 — エディタのプロパティ欄、
一括管理、キーの定義 — の語彙と流れを定める。実測の例は最後の節に置く。

---

## 1. エディタのプロパティ欄

- プロパティ欄は、表示メニューの「プロパティ欄」で出し入れする
  （選択は設定に記憶される）。ノートを開くと、エンジンの
  `parse_properties` が読んだ領域の 1 行ごとに、型に合わせた入力が出る。
- 型と入力の対応（エンジンの閉じた語彙）:
  - `string` は 1 行入力。`empty`（値のないキー）も 1 行入力。
  - `number` は数値欄（小数可）。
  - `boolean` はチェックボックス（`true` / `false`）。
  - `date` は日付の選択（`YYYY-MM-DD`）。日時の形
    （`YYYY-MM-DDTHH:MM:SS` と RFC 3339）は 1 行入力で、形式の検査は
    エンジンの `set` の値の検査が担う。
  - `list` はタグ入力（追加・削除・Enter で確定。1 項目が 1 op）。
  - `other`（編集不可）は元の行を読み取り専用で見せ、固定の 1 文を
    出す。キーが複数行にまたがるときは、その行帯を出す。
- 編集は、エンジンの `apply_property_ops` への op 1 つ（`set` /
  `remove` / `rename_key` / `list_add` / `list_remove`）で、エディタの
  文章に 1 回の取り消し（Ctrl+Z）で戻る 1 ステップとして反映される。
  プロパティの領域の外のバイトは動かない。保存は従来どおり、保存の
  操作が担い、そのときエンジンの `save_note` / `save_note_as` が
  文字コード・BOM・改行を守る。
- 補完は、ノートのフォルダ全体の観察（`props_inventory_vault`）から
  出す。キー名は使用数の降順（同数は辞書順、エンジンの並びのまま）。
  値の候補はそのキーの観察済みの値。定義ファイル（`.sieve-notes/
  properties.json`）にあるキーは、説明をツールチップ、必須に印、
  `values` がある型はコンボボックス（現在値が選択肢の外にあれば
  一覧に加える）、型の既定を入力の既定に使う。
- 「プロパティの差分を見る」は、保存前のノートと、ディスクのノートの
  プロパティ領域だけを比べる（本文は出ない。共通の前後の行は除く）。
- 欄の下の静かな箇条書きは、エンジンの `diagnose_vault`（`properties`
  あり）が返した、開いているノートの 4 種の所見
  （`property_missing_required`・`property_type_mismatch`・
  `property_value_not_allowed`・`property_key_variant`）である。
  保存は止めない。
- 新規ノートのテンプレートは 16 種。プロパティつきの 4 種
  （`props_memo.md` メモ、`props_meeting.md` 会議、`props_reading.md`
  読書、`props_daily.md` 日報）は、既存の `{{title}}` / `{{date}}` /
  `{{ask:...}}` の仕組みをそのまま使う。

## 2. 一括管理（「ノートを探す」のプロパティ）

- 対象のノートは、選んだ値の該当ノート（置き換えのとき。`set` が
  無条件なので、古い値をもつノートだけを安全な対象にする）、
  その他の操作では選んだキーの該当ノート。既定ですべてにチェックが
  付き、チェックで絞れる。
- 操作は 5 種で、op の形はエンジンのもの:
  - キーの名前を変える = `rename_key`
  - 値を別の値に置き換える = `set`（型は定義 → 単一の観測型 → string
    の順で決める）
  - このキーを消す = `remove`
  - リストに値を足す・外す = `list_add` / `list_remove`
- **予定を見る**が先。エンジンの `props_apply_vault`（dry run）が、
  ノートごとのプロパティ領域の変更行（変更前・変更後）と、最初の
  拒否（理由の語）を返す。件数は変わる・変わらない・拒否。
  変わらない = 対象 − 変わる − 拒否。
- **適用**は、予定を見た後の明示の操作。確認の文が件数を出す。
  実行時も同じ関数の `execute=True` で、元のバイトが予定と同じことを
  エンジンの源の関門（`source_changed`）が確かめ、1 つでも違えば
  何も書かない。
- **元に戻す**は、エンジンの `undo` の通り道（`undo_apply_log`）。
  適用が書いた undo log（`props-<時刻>.json`）は、アプリのデータの
  場所（`~/.sieve_tray/property-undo/`。ノートのフォルダの外）に残り、
  新しいものから 20 件まで保つ。

![一括管理の予定（日本語の画面）](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/props-plan-ja.png)

![The bulk plan (the English screen)](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/props-plan-en.png)

- 履歴の画面の「プロパティの操作」は、`property_runs` 表から
  日時・フォルダ・操作・キー・件数（変わる/変わらない/拒否）・
  元に戻せるかを出す。保存は許可リスト方式（`PROPERTY_RUN_ALLOWLIST`）
  で、キーの名前・操作の種類・件数・log のファイル名だけが列に入る。
  **プロパティの値は、呼び出し側が渡しても構造的に落ちる。**

## 3. キーの定義

- **定義を編集**は、表（キー・型・必須・説明・入力例・選択肢）で
  編集し、**保存の前に**作った文章をエンジンの
  `load_properties_definition` で点検する。点検を通らなければ、
  エンジンの語（`unreadable`・`bad_json`・`bad_schema`・`unknown_key`・
  `bad_type`・`bad_values`・`bad_required`・`bad_text`）とキーの名前を
  出して書かない。
- 保存の前に差分（新規は全文）を見せる。書き先は
  `<vault>/.sieve-notes/properties.json`（なければフォルダごと作る）。
  整形は 2 字下げ・LF・末尾に改行、`ensure_ascii=False`、キーは
  名前順。

## 4. 実測の例

- 設計の 3 ノートのフォルダ（`a.md` が `status: draft` と
  `tags: [x]`、`b.md` が `status: published` と `Tags: [y]`、
  `c.md` が `status: draft`）で、プロパティの一覧は `status`
  （使用 3・string・値 `draft` 2 と `published` 1）、`tags` 1、
  `Tags` 1 に表記ゆれの印。`draft` の該当ノートは `a.md` と `c.md`。
- `draft` → `review` の置き換えの予定: 変わる 2・変わらない 0・
  拒否 0。各ノートの差分は `status:` の 1 行だけ
  （`status: draft` → `status: review`）。適用して**元に戻す**で、
  3 ノートのバイトはすべて元に戻る。履歴の表には値の文字が入らない。
