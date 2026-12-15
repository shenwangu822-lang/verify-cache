# verify-cache（差分再検証）

**毎回全チェックを回さないでください。入力が変わったチェックだけ
再実行します。**

[English README](README.md)

verify-cacheは、1ファイル・依存ゼロのPython製・差分再検証
ツールです。チェック（コマンド＋依存するファイル）をJSONで
宣言すると、コマンドと宣言した入力ファイルの*内容*を
SHA-256でハッシュします（時刻ではありません）。キーが前回と
一致するチェックは結果を再利用し、変わったものだけ実行します。

小さなプロジェクトと、AIコーディングエージェントの作業ループ
向けです。小さな編集のたびに検証一式を回し直し、その大半が
変わっていないものの再確認になっている場面で効きます。

## 使い方（30秒）

Python 3.8以降が必要です。依存はありません。`verify_cache.py`を
どこかにコピーするか、このリポジトリをクローンしてください。

```bash
cd examples
python3 ../verify_cache.py checks.json
# PASS compile hello.py
# PASS compile util.py
# ran=2 reused=0 all_pass=True

python3 ../verify_cache.py checks.json
# PASS compile hello.py
# PASS compile util.py
# ran=0 reused=2 all_pass=True
```

`examples/src/hello.py`を編集して再実行すると、`hello.py`を
入力に宣言したチェックだけが再実行されます。

## チェックの宣言

`checks.json`はチェックのリストです。各チェックは`name`、
`command`（argvのリスト、シェルなしで実行）、`inputs`
（結果が依存するファイル）を持ちます。

```json
[
  {"name": "compile foo.py",
   "command": ["python3", "-m", "py_compile", "src/foo.py"],
   "inputs": ["src/foo.py", "src/bar.py"]},
  {"name": "unit tests",
   "command": ["python3", "-m", "unittest", "discover", "-s", "tests"],
   "inputs": ["src/foo.py", "src/bar.py", "tests/test_foo.py"]}
]
```

```bash
python3 verify_cache.py checks.json            # 差分実行
python3 verify_cache.py checks.json --full     # キャッシュ無視・全実行
python3 verify_cache.py checks.json --cache my-cache.json
```

キャッシュは既定で、チェックファイルの隣の
`checks.json.cache.json`です。終了コードは全合格で0、
1件でも失敗で1です。

## 実測

実在の26ファイルのプロジェクトで、1ファイル変更時の再検証
CPU時間は全再実行の**0.035倍**でした。全ファイル変更時も
0.95倍で、ハッシュの固定費は誤差範囲でした。注入した構文
エラーは検出されました（該当チェックが再実行され失敗）。

これは1つのプロジェクト・1台のマシンでの数字です。効果は、
チェック自体の重さと入力ハッシュの重さの比で決まります。
チェックが重いほど節約が大きくなります。

## 限界 — 使う前に必ず読んでください

この道具は完全性と引き換えに速度を得ています。その交換が
安全なのは、次の条件のもとだけです。

- **コマンドは決定的であること。** 乱数・時刻・ネットワークに
  依存するコマンドは、古い結果をキャッシュから再生しえます。
- **入力宣言が完全であること。** 宣言していないファイルを読む
  チェックは、そのファイルの変更が見えず、古い結果を再利用
  しうる。自信がないチェックはverify-cacheに入れず、
  全実行してください。
- **失敗した結果も再利用されます。** 合格だけではありません。
  宣言した入力の外の理由（例: 入っていなかったツールを
  後から入れた）で失敗していた場合、入力が変わるか
  `--full`で実行するまで、キャッシュされた失敗が再生されます。
- **キャッシュキーに含まれないもの:** 作業ディレクトリ、
  環境変数、コマンドが呼ぶツール自体の版、verify-cache自体の版。
  これらの変更ではキャッシュは無効化されません。
- 入力ファイルが存在しない場合は固定の印としてハッシュされる
  ため、後でファイルを作るとキーが変わり再実行されます。
- **最終受入では`--full`を実行してください。** 納品・リリース・
  マージの前です。キャッシュは作業中の再検証を速くする
  ためのもので、最後の全実行の代わりにはなりません。

## 向いていない場合

依存関係の追跡とキャッシュを持つビルドシステム（Bazel、Nx、
Turborepo、Gradle等）を既に使っているなら、そちらを使って
ください。依存グラフを知っているのはそちらで、verify-cacheは
知りません。verify-cacheは、その仕組みを入れるほど大きくない
プロジェクトと、チェックを手で宣言するエージェント作業向けです。

## テスト

```bash
python3 -m unittest discover -s tests -v
```

## ライセンス

MIT。[LICENSE](LICENSE)を参照してください。

AIの支援を受けて開発しています。上記の実測と限界は、AIの
主張ではなく実際に動かした結果です。

<!-- BOOTHリンクの置き場所: URLが確定したらここに入れる。
     控えめな一文の案:
     同じ作者のより大きな検証・開発支援ツールはBOOTHで
     公開しています: <URL> -->
