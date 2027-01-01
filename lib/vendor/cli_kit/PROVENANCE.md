# CLI Kit renderer excerpt

- Original project: [Ben Gordon / benjilx/cli-kit](https://github.com/benjilx/cli-kit)
- Exact commit: [83e2afdfcef84feacfdcffc7ce8b6fbb4daf3f3a](https://github.com/benjilx/cli-kit/commit/83e2afdfcef84feacfdcffc7ce8b6fbb4daf3f3a)
- Source: [cli_kit.py, lines 32–779](https://github.com/benjilx/cli-kit/blob/83e2afdfcef84feacfdcffc7ce8b6fbb4daf3f3a/cli_kit.py#L32-L779)
- Exact excerpt SHA-256 (original lines 32–779, including source line endings): `d35d963e7ee4a2827a13462c1ef324f1fd14527650e9a148f64db90e3dccc3b8`
- Source Git blob: `f6cb3bc357fac4d6d442e50e8d8182b7e91a1387`
- Original LICENSE Git blob: `019c0811abcf1c4d8ddece593c225f838fcd7c1d`
- License: MIT, Copyright (c) 2026 Ben Gordon. See the complete unmodified [LICENSE](LICENSE).

`frames.py` is the verbatim contiguous rendering excerpt with a source notice
and the two original standard-library imports (`math`, `time`) it requires.
The excerpt includes the spinner frame data, one-line bars (including animal,
blood-red and tqdm-style bars), and two-line braille toys. It excludes
upstream process wrappers, terminal input/permission/interaction logic,
network commands, filesystem mutations, and the remainder of CLI Kit.
Toy Box's terminal lifecycle and CLI are authored separately in
`lib/toybox_animation.py`. No upstream execution, installation, or download
is needed at runtime; updates should be explicit reviewed source changes.

The original MIT license continues to govern the vendored excerpt, separately
from the original Post-Apollo material described in the repository's LICENSE.md.
