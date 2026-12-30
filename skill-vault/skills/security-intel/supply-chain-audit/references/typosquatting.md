# Typosquatted and suspicious packages

How to decide whether a dependency name is a squat or a package is malicious, without installing it.

## Mutation primitives

Attackers register near-misses of popular names. `scripts/typosquat_screen.py mutate --name <legit>` prints these variants.

| Primitive | Legitimate | Squat |
|---|---|---|
| Adjacent swap | requests | reqeusts |
| Omission | requests | requsts |
| Repetition | requests | reqquests |
| Keyboard neighbour | requests | rewuests |
| Delimiter swap | cross-env | crossenv, cross_env |
| Word order | python-dateutil | dateutil-python |
| Suffix or "official" variant | lodash | lodash-js, lodashs |
| Scope confusion (npm) | @types/node | types-node |
| Hallucinated name ("slopsquatting") | a plausible name an assistant invented | registered later by an attacker |

## Screening

- Offline near-miss screen of names: `python3 scripts/typosquat_screen.py screen --ecosystem npm --name <name>` or pipe a manifest diff with `--stdin`. Exit 1 means at least one name needs triage.
- `scripts/supply_chain_check.py` screens every direct dependency in the manifests (`SC-TYPOSQUAT`).
- The built-in seed is small. For real coverage pass a top-N list with `--corpus`: PyPI top packages as JSON (`{"rows":[{"project":...}]}`), an npm registry search result (`{"objects":[{"package":{"name":...}}]}`) or a plain JSON list of names. Use `npm=FILE` or `pypi=FILE` to scope a list to one ecosystem.
- Scoped npm names (`@scope/name`) are skipped by the screen: verify that the scope is the one you expect instead.

## Pre-install gate for suggested dependencies

Before adding any dependency suggested by an assistant, a tutorial, an issue comment or a pasted snippet:

1. Screen the name offline (above).
2. Confirm it exists and is the intended project: the registry page links to the repository you expect, and that repository's README names this exact package.
3. A name that does not exist on the registry is itself a warning: do not "try installing it", and do not register-check by installing. Find the real name from the project's own documentation.
4. Only then add it, with an exact version, and regenerate the lockfile.

## Triage signals

`python3 scripts/typosquat_screen.py enrich --ecosystem npm --name <name>` fetches these (online; it sends the names to the public registry, so ask first for private names).

| Signal | Suspicious value |
|---|---|
| Edit distance to a popular name | 1-2, or a delimiter swap |
| Age | first release less than 90 days ago |
| Downloads | under 1000 per week (npm) |
| Install scripts | `preinstall`, `install`, `postinstall`; sdist-only Python package (build code runs at install) |
| Maintainer | different from the legitimate package's maintainers, or a new maintainer added just before a release |
| Repository link | missing, or pointing at the legitimate project it imitates |
| Releases | one or two versions, or a sudden major version jump that adds install scripts |

High risk = small distance to a popular name AND at least one of: young, low downloads, install scripts.

## Inspecting a package without running it

```bash
# npm: get the tarball URL, download, list and read; nothing executes
url=$(npm view <name>@<version> dist.tarball)
mkdir -p "$TMPDIR/pkg" && cd "$TMPDIR/pkg"
curl -fsSLo pkg.tgz "$url" && tar -tzf pkg.tgz | head -50
tar -xzf pkg.tgz && cat package/package.json

# PyPI: read the file URLs from the JSON API, download one archive, list it
curl -fsSL "https://pypi.org/pypi/<name>/<version>/json" | python3 -c 'import json,sys; [print(u["packagetype"], u["url"]) for u in json.load(sys.stdin)["urls"]]'
```

Do this in a disposable directory or container, never inside the project.

Malicious indicators in the contents:

- Install hooks that run network commands (`curl`, `wget`, `fetch`, `http.get`, `requests.post`) or spawn shells.
- Reads of credentials or environment: `~/.npmrc`, `~/.aws`, `~/.ssh`, `~/.config`, browser profiles, `process.env` dumped wholesale, `os.environ` sent anywhere.
- Obfuscation: long base64 or hex strings passed to `eval`, `Function`, `exec`, `compile`, `child_process`; minified code in a package that is otherwise source.
- Binary blobs or downloaders that fetch a second stage.
- Code that differs from the linked repository at the same version tag.

## If a malicious package was installed

1. Stop: do not run the project again on that machine.
2. Remove the package, pin the legitimate one, regenerate the lockfile.
3. Treat every credential reachable from the machines and CI runners that installed it as leaked: registry tokens, cloud keys, SSH keys, `.env` values. Follow the secrets-management method (revoke first).
4. Check CI logs and outbound network logs for the window since the install.
5. Report the package to the registry's security contact.
