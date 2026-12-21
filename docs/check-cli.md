# コマンドラインの点検（`docs/check-cli.md`）

`sieve-tray check PATH...` は、共有前の書き出し（Gate）と同じ観察を、
ファイルとフォルダに実行します。ファイルごとに、隠れた文字（種類の
語とページ番号つき）と不可視文字を報告します。何も書き出さず、元の
ファイルは変わりません。

## 使い方

```bash
python3 sieve_tray.py check docs
```

- `--format text|json|github` で出力の形を選びます（`github` は
  workflow の注釈の形）。
- `--exclude <pattern>` で対象から外す、`--only-hidden` で隠れた文字
  だけに絞る、`--strict` で不可視文字も失敗として扱う、が効きます。
- 終了コードは 0（見つからない）/ 1（見つかった）/ 2（実行できな
  い）です。
- フォルダの対象は、既定で `.obsidian/` と `.trash/` を飛ばします
  （`--include-hidden-dirs` で含めます）。

## コミットの前に自動で点検する

同じ点検が、pre-commit のフックでコミットの前に走ります:

```yaml
repos:
  - repo: https://github.com/neguseatama/sieve-tray
    rev: v2.38.0
    hooks:
      - id: sieve-check
```

## workflow の中で点検する

GitHub Actions のワークフローからは、アクションとして呼べます:

```yaml
- uses: neguseatama/sieve-tray@v2.38.0
  with:
    paths: docs
```

## 同じ値に同じ記号

共有前の書き出し（Gate）では、繰り返し現れる値を同じ記号で伏せられ
ます。ページでは「同じ値には同じ記号」のチェックボックス（既定オフ
— 出現順の番号のラベルはそのままです）、コマンドラインでは
`gate --redact-same-value` が同じ選択を渡します。
