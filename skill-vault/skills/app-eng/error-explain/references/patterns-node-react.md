# Node.js, npm and React error patterns

Explanations only; changing code is `debug-root-cause` (or `build-fixer` for build and type errors). Normalised signatures use `{placeholder}` for variable parts.

## Node.js runtime

| Signature | Means | Likely causes | Where to look |
|---|---|---|---|
| `Cannot find module '{module}'` (`MODULE_NOT_FOUND`) | `require` could not resolve the name | package not installed, typo, wrong relative path, broken `node_modules` | `npm ls {module}`, `package.json` dependencies, the import path |
| `ERR_MODULE_NOT_FOUND` / `Cannot use import statement outside a module` | ESM and CommonJS mixed | missing file extension on a local ESM import, missing `"type": "module"`, CJS-only package imported as ESM | `package.json` `type`, file extension (`.mjs`/`.cjs`), the import statement |
| `TypeError: Cannot read properties of undefined (reading '{prop}')` | accessed a property on `undefined` | value never set, async result not awaited, response shape differs from the assumption | the first application frame; trace where the object comes from |
| `TypeError: {name} is not a function` | the value is not callable | default versus named import mismatch, circular import returning a partial module, wrong export | `console.log(typeof {name})`, the module's export style |
| `SyntaxError: Unexpected token '<'` (parsing JSON) | got HTML where JSON was expected | an error page, 404, login redirect or proxy page returned | log status code, `content-type` and the first 200 characters of the body |
| `SyntaxError: Unexpected end of JSON input` | empty or truncated body | 204 response, network cut, empty file | body length, response status |
| `UnhandledPromiseRejection` | a rejected promise had no handler | missing `await`, missing `.catch`, fire-and-forget call | the frame that created the promise |
| `ENOENT: no such file or directory, open '{path}'` | path does not exist | relative path resolved against an unexpected working directory, typo | `pwd`, `path.join(__dirname, ...)` versus a bare relative path |
| `EACCES: permission denied` | OS refused access | file owned by another user, writing into a system directory, global npm prefix owned by root | `ls -la {path}`; for global npm, use a user-level prefix or a version manager instead of `sudo` |
| `EMFILE: too many open files` | file-descriptor limit hit | handles not closed, too many watchers | `ulimit -n`, streams and watchers that are never closed |
| `EADDRINUSE: address already in use :::{port}` | port taken | another instance or process still running | `lsof -i :{port}` |
| `FATAL ERROR: ... JavaScript heap out of memory` | V8 heap limit reached | leak, loading a large dataset at once, runaway recursion | memory over time; streaming instead of loading everything (`perf-investigator` for leaks) |
| `ERR_INVALID_CALLBACK` / `ERR_INVALID_ARG_TYPE` | wrong argument to a core API | callback API called promise-style, or vice versa | the call site and the API's documented signature |
| process exits with `SIGTERM` / `SIGINT` | killed from outside | orchestrator stop, Ctrl+C, deploy | whether a graceful shutdown handler exists |
| network codes `ECONNREFUSED`, `ENOTFOUND`, `ETIMEDOUT`, `ECONNRESET` | see [patterns-network.md](patterns-network.md) | | |

## npm

| Signature | Means | Likely causes | Where to look |
|---|---|---|---|
| `ERESOLVE unable to resolve dependency tree` | peer dependency conflict | two packages require incompatible versions of a peer | `npm ls {package}`, `npm explain {package}`; `--legacy-peer-deps` hides the conflict, it does not resolve it |
| `EINTEGRITY sha512-...` | downloaded tarball does not match the lockfile hash | corrupted cache, a republished package, a proxy rewriting content | `npm cache verify`; investigate before trusting a changed hash |
| `npm ERR! code E404` | package or version not in the registry | typo, private package without auth, unpublished version | registry configuration, package name and version |

## React and Next.js

| Signature | Means | Likely causes | Where to look |
|---|---|---|---|
| `Hydration failed because the initial UI does not match` / `Text content does not match server-rendered HTML` | server HTML differs from the first client render | `Date`, `Math.random()`, `window`/`localStorage` read during render, locale formatting, invalid nesting (`<p><div>`) | the component in the warning; anything non-deterministic in render |
| `Invalid hook call` | hook called outside a component body, or two React copies | hook in a plain function or class, duplicated `react` in `node_modules` | `npm ls react` (exactly one copy expected) |
| `Rendered more hooks than during the previous render` | hook order changed between renders | conditional hook, hook in a loop, early return before hooks | the component's hook calls |
| `Maximum update depth exceeded` | render loop | `setState` in an effect without deps, object or array literal in a dependency list | the effect's dependency array |
| `Can't perform a React state update on an unmounted component` | async work finished after unmount | missing effect cleanup, no abort on fetch | effect cleanup functions |
| `Each child in a list should have a unique "key" prop` / `two children with the same key` | missing or duplicate keys | index as key on a reordering list, duplicate IDs in data | the `map()` producing the list, the data's IDs |
| `Objects are not valid as a React child` | rendering an object | rendering a whole object or a `Date` instead of a field | the JSX expression in the component |
| `Cannot read properties of undefined (reading 'map')` | list rendered before data arrived | no loading state, API returned a different shape | initial state and loading branch |
| `You're importing a component that needs useState` / `headers() expects requestAsyncStorage` | server/client component boundary crossed | client hook in a server component, server-only API in a client file | the file's `"use client"` directive and imports |
| `Module not found: Can't resolve 'fs'` | Node-only module bundled for the browser | server code imported into a client file | the import chain from the client entry |
| `Cannot access '{name}' before initialization` | temporal dead zone, often a circular import | modules importing each other | the import graph between the two modules |
