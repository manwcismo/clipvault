Look at the bundled sample history (read-only commands only — `list` /
`search` / `export` don't modify it):

```bash
python -m clipvault --store examples/sample-history.json list
python -m clipvault --store examples/sample-history.json search welcome
```

To experiment with `add` / `pin` / `delete`, copy it first so the sample
stays pristine:

```bash
cp examples/sample-history.json /tmp/clipvault-sample.json
python -m clipvault --store /tmp/clipvault-sample.json add "hello"
python -m clipvault --store /tmp/clipvault-sample.json list
```
