# Third-party notice

## axe-core 4.14.0 (`axe-core/`)

- Files: `axe-core/axe.min.js`, `axe-core/LICENSE`, `axe-core/LICENSE-3RD-PARTY.txt`, copied unchanged from the npm package `axe-core@4.14.0` (Deque Systems, Inc.).
- Upstream: github.com/dequelabs/axe-core, tag `v4.14.0`, commit `e797173108eadfa4355fe06af331791734e1757f`.
- npm tarball integrity: `sha512-9WTZxEjsZ7b13TH8JPmbV2z8CHbl80/2hm3XPEG4JgNdQLK81IBRXmSxHfMAOkSqQeRxT/0dwNDz2GOm3zzpcQ==` (shasum `a9819d3932a8198fbe935d8cbd8afcdfecbcf31d`), checked against the registry before extraction.
- SHA-256 of `axe.min.js`: `20c09fe157a8a34a30e241aaa1fcdade657734f08ab379ecfbeb7d45cc46e878`. `scripts/axe_run.py` refuses to run when the file does not match this value (`AXE_SHA256`).
- License: Mozilla Public License 2.0, full text in `axe-core/LICENSE`. The bundle includes MIT-licensed parts listed in `axe-core/LICENSE-3RD-PARTY.txt`. The files are not modified; the MPL source form is the upstream repository at the commit above.

Updating: download the new version with `npm pack axe-core@<version>` into an empty temporary folder, compare the tarball hash with `npm view axe-core@<version> dist.integrity`, extract only these three files, then update `AXE_VERSION` and `AXE_SHA256` in `scripts/axe_run.py`, this notice and the SKILL.md Requirements line. `tests/test_axe_run.py` fails until all of them agree.

## a11y.js

Written for this skill (no upstream source); it contains no axe-core code.
