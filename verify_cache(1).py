#!/usr/bin/env python3
"""verify-cache: differential re-verification for check suites.

Don't make your AI coding agent (or yourself) re-run every check on
every iteration. Re-run only the checks whose inputs changed.

How it works:
- You declare your checks in a JSON file:
  [{"name": ..., "command": [...argv...], "inputs": [file paths...]}, ...]
- The cache key is SHA-256(command + content hashes of the declared
  input files). Content hashes, not timestamps.
- A check whose key matches the previous run reuses its stored result
  (exit code, stdout, stderr); only changed checks actually run.
- ``--full`` ignores the cache and re-runs everything.

Prerequisites and limits (please read before relying on this):
- Commands must be deterministic: no randomness, wall-clock time, or
  network dependence. A non-deterministic command can return a stale
  result from the cache.
- Input declarations must be complete. If a check reads a file you did
  not declare, changes to that file are not detected and a stale
  result may be reused. When in doubt, leave the check out.
- Failed results are reused too, not just passing ones. If a check
  failed for a reason outside its declared inputs (for example a
  missing tool that you have since installed), the cached failure is
  replayed until an input changes or you run with ``--full``.
- The cache key does not include: the working directory, environment
  variables, the version of the tools your command invokes, or this
  tool's own version. Changes in any of those are invisible to the
  cache.
- A missing input file is hashed as a fixed "MISSING" marker, so
  creating the file later does change the key and re-runs the check.
- Use ``--full`` for final acceptance / before shipping. The cache is
  for speeding up re-verification while you work, not a substitute
  for a full run at the end.

Usage:
    python3 verify_cache.py checks.json [--cache cache.json] [--full]
Exit code: 0 if all checks pass, 1 if any check fails, 2 on usage error.

Standard library only. Python 3.8+.

---

verify-cache: チェック一式の差分再検証ツール。

AIコーディングエージェント（や自分自身）に毎回全チェックを
回させないでください。入力が変わったチェックだけ再実行します。

仕組み:
- チェック清单JSON: [{"name": ..., "command": [...argv...],
  "inputs": [ファイルパス...]}, ...]
- キー = SHA-256(コマンド + 宣言した入力ファイルの内容ハッシュ列)。
  時刻ではなく内容のハッシュです。
- キーが前回と一致するチェックは結果（終了コード・標準出力・
  標準エラー）を再利用し、変わったものだけ実行します。
- ``--full`` でキャッシュを無視して全再実行します。

前提と限界（使う前に必ず読んでください）:
- コマンドは決定的であること（乱数・時刻・ネットワークに
  依存しない）。非決定的なコマンドは古い結果を返しえます。
- 入力宣言が完全であること。未宣言の入力が変わっても検出できず、
  古い結果を再利用しうる。宣言に自信がないチェックは入れない。
- 失敗した結果も再利用されます。宣言した入力の外の理由
  （例: 入っていなかったツールを後から入れた）で失敗していた
  場合、入力が変わるか ``--full`` で実行するまで、キャッシュ
  された失敗が再生されます。
- キャッシュキーに含まれないもの: 作業ディレクトリ、環境変数、
  コマンドが呼ぶツール自体の版、このツール自体の版。
  これらの変更はキャッシュから見えません。
- 入力ファイルが存在しない場合は固定の "MISSING" として
  ハッシュされるため、後でファイルを作るとキーが変わり
  再実行されます。
- 最終受入・納品前の確認は ``--full`` の全再実行で行って
  ください。キャッシュは作業中の再検証を速くするためのもので、
  最後の全実行の代わりにはなりません。

使い方:
    python3 verify_cache.py checks.json [--cache cache.json] [--full]
終了コード: 全チェック合格で0、1件でも失敗で1、使い方の誤りで2。

標準ライブラリのみ。Python 3.8以降。
"""
import hashlib
import json
import os
import subprocess
import sys


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def check_key(check):
    h = hashlib.sha256()
    h.update(json.dumps(check["command"]).encode())
    for path in check["inputs"]:
        h.update(path.encode())
        h.update(_sha256_file(path).encode() if os.path.exists(path)
                 else b"MISSING")
    return h.hexdigest()


def run_checks(checks, cache_path, full=False):
    cache = {}
    if not full and cache_path and os.path.exists(cache_path):
        with open(cache_path, encoding="utf-8") as f:
            cache = json.load(f)
    results, ran, reused = [], 0, 0
    new_cache = {}
    for check in checks:
        key = check_key(check)
        if not full and key in cache:
            entry = cache[key]
            reused += 1
        else:
            proc = subprocess.run(check["command"], capture_output=True,
                                  text=True)
            entry = {"name": check["name"], "returncode": proc.returncode,
                     "stdout": proc.stdout, "stderr": proc.stderr}
            ran += 1
        new_cache[key] = entry
        results.append(entry)
    if cache_path:
        with open(cache_path, "w", encoding="utf-8", newline="") as f:
            json.dump(new_cache, f)
    return {"results": results, "ran": ran, "reused": reused,
            "all_pass": all(r["returncode"] == 0 for r in results)}


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    checks_path = argv[1]
    cache_path = checks_path + ".cache.json"
    full = "--full" in argv
    if "--cache" in argv:
        cache_path = argv[argv.index("--cache") + 1]
    with open(checks_path, encoding="utf-8") as f:
        checks = json.load(f)
    out = run_checks(checks, cache_path, full=full)
    for r in out["results"]:
        print(f"{'PASS' if r['returncode'] == 0 else 'FAIL'} {r['name']}")
    print(f"ran={out['ran']} reused={out['reused']} "
          f"all_pass={out['all_pass']}")
    return 0 if out["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
