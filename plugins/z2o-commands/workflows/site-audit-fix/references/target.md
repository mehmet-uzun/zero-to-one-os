# target.json contract (site-audit-fix G0)

Every site repository that site-audit-fix may touch has a `target.json` at its root. The G0 step reads it, proves on the live site that it describes the right target, and stops when it cannot. The workflow never writes this file; the person who owns the repository does. Example: [target.example.json](target.example.json).

| Field | Required | Meaning |
|---|---|---|
| `url` | yes | Live site URL with `https://`. |
| `type` | yes | `wp` (WordPress) or `static`. |
| `env` | no | `staging` or `prod`. Staging must carry `noindex`, prod must not. |
| `fingerprint` | one of the two | A distinctive string that appears in the live HTML of this site only (a build id, a theme comment). |
| `install_date` | one of the two | WordPress only: the date of the first post (`/wp-json/wp/v2/posts?per_page=1&orderby=date&order=asc`), which is the install date. |
| `ssh_alias` | for backups | SSH host alias used for the read-only backup copy (rsync, wp-cli export). |
| `remote_path` | for backups | WordPress root or document root on the server. |
| `theme` | WordPress | Theme folder name under `wp-content/themes/`. |
| `key` | no | Backup folder name under `paths.backups_root`; default: the profile `sites[].key` of this repository, else the repository folder name. |

Rules:

- `url` and at least one of `fingerprint` and `install_date` must be present, or G0 stops and lists the missing fields.
- A fingerprint that is missing from the live HTML, or an install date that differs, stops the run: one hosting panel can serve several sites that look alike.
- Earlier Turkish field names are still read: `tur` (`statik` for static), `ortam`, `uzak_yol`, `tema`, `parmak_izi`, `kurulum_tarihi`, `anahtar`. When both spellings are present the English one wins.
- No secrets in this file: the SSH alias points at the user's own SSH configuration.
