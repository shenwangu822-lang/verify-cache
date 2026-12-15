# verify-cache

**Don't re-run every check on every iteration. Re-run only the checks
whose inputs changed.**

[日本語版 README](README.ja.md)

verify-cache is a single-file, zero-dependency Python tool for
differential re-verification. You declare your checks (a command plus
the files it depends on) in a JSON file. On each run, verify-cache
hashes the command and the *contents* of the declared input files
(SHA-256, not timestamps). Checks whose key is unchanged reuse their
previous result; only changed checks actually run.

It is built for small projects and for AI coding-agent work loops,
where the same verification suite is re-run after every small edit
and most of it is re-checking things that did not change.

## Quick start (30 seconds)

Requires Python 3.8+. No dependencies — copy `verify_cache.py`
anywhere, or clone this repository.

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

Now edit `examples/src/hello.py` and run again: only the check that
declares `hello.py` as an input re-runs.

## Declaring checks

`checks.json` is a list of checks. Each check has a `name`, a
`command` (argv list, run without a shell), and `inputs` (the files
the command's result depends on):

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
python3 verify_cache.py checks.json            # differential run
python3 verify_cache.py checks.json --full     # ignore cache, run all
python3 verify_cache.py checks.json --cache my-cache.json
```

The cache defaults to `checks.json.cache.json` next to your checks
file. Exit code is 0 if all checks pass, 1 if any fail.

## Measured effect

On a real 26-file project, changing one file and re-verifying took
**0.035× the CPU time** of a full re-run. When every file changed,
it took 0.95× — the hashing overhead stayed within noise. An injected
syntax error was detected (the affected check re-ran and failed).

These numbers are from one project and one machine; your mileage
depends on how expensive your checks are compared with hashing their
inputs. The more expensive the check, the more you save.

## Limits — read before relying on this

This tool trades completeness for speed, and the trade is only safe
under these conditions:

- **Commands must be deterministic.** No randomness, wall-clock time,
  or network dependence. A non-deterministic command can replay a
  stale result from the cache.
- **Input declarations must be complete.** If a check reads a file
  you did not declare, changes to that file are invisible and a stale
  result may be reused. When in doubt, leave the check out of
  verify-cache and run it in full.
- **Failed results are reused too**, not just passing ones. If a
  check failed for a reason outside its declared inputs — say a tool
  was missing and you have since installed it — the cached failure is
  replayed until an input changes or you run with `--full`.
- **The cache key does not include** the working directory,
  environment variables, the version of the tools your command
  invokes, or verify-cache's own version. Changes in any of those do
  not invalidate cached results.
- A missing input file is hashed as a fixed marker, so creating the
  file later changes the key and re-runs the check.
- **Run `--full` for final acceptance** — before shipping, releasing,
  or merging. The cache speeds up re-verification while you work; it
  is not a substitute for one full run at the end.

## When not to use it

If you already use a build system with real dependency tracking and
caching (Bazel, Nx, Turborepo, Gradle, …), use that instead — it
knows your dependency graph and verify-cache does not. verify-cache
is for projects too small for that machinery, and for agent loops
where checks are declared by hand.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT. See [LICENSE](LICENSE).

Developed with AI assistance; the measurements and limits above are
from actually running it, not from the AI's say-so.

<!-- BOOTH link placeholder: add the shop URL here once confirmed.
     Suggested one-liner (keep it understated):
     Larger verification and development tools by the same author are
     available on BOOTH: <URL> -->
