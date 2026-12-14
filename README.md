# EnvDrift

Check a local dotenv file against a shared template without printing values.

## Installation

Copy `envdrift.py` into your project. Python 3.10 or newer is the only requirement.

## Usage

Run from the directory containing `.env` and `.env.example`, or supply the
actual file first and template second.

```sh
python3 envdrift.py
python3 envdrift.py --json
python3 envdrift.py examples/demo.env examples/demo.env.example
```

The demo intentionally exits with 1 and prints the following findings.

```text
Missing: REGION
Undocumented: DEBUG
Empty: PORT
Duplicates env: HOST
```

With `--json`, the same comparison produces sorted key lists.

```json
{"missing": ["REGION"], "undocumented": ["DEBUG"], "empty": ["PORT"], "duplicates_env": ["HOST"], "duplicates_example": []}
```

| Exit | Meaning |
| --- | --- |
| 0 | No findings |
| 1 | Configuration inconsistencies |
| 2 | Invalid arguments, unreadable file or malformed assignment |

File errors use stderr in text mode and an `error` object on stdout in JSON mode.
Argument errors use argparse's standard stderr output.

## Rules and limitations

- Use UTF-8 and one assignment per line. Names are case-sensitive and match
  `[A-Za-z_][A-Za-z0-9_]*`. Blank lines and full-line hash comments are ignored.
- Values can contain equals signs. Single and double quotes are supported.
  A hash after whitespace can introduce a comment. `A=#literal` is nonempty.
- Empty template placeholders are allowed. Any empty assignment in the actual
  file is reported, including empty quotes. Quoted spaces count as content.
  Duplicate names are checked independently in both files.
- No multiline values, export prefixes, shell evaluation, interpolation,
  type checks or comparison of value contents.

## Security

Only pass file paths as arguments. Reports include key names, which can reveal
internal service names. Keep logs private when appropriate. Files are read
locally into memory. Keep real values out of Git, including the tracked demo
files and templates. The demo uses fake data.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

MIT licensed.
