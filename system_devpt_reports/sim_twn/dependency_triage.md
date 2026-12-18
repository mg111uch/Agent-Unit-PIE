# Dependency risk triage (H51 · L6)

Measured **2026-12-09** from `npm audit --json` in the external FireFlow repo, run twice
(full set and `--omit=dev`). No package was installed, upgraded or removed; all decisions
below are proposals that need a human `npm` run. Advisory text is summarised, not copied.

## Summary

| Project | Total | Critical | High | Moderate | Low | Prod-tree | Fix-now proposals |
|---|---|---|---|---|---|---|---|
| backend | 50 | 3 | 20 | 24 | 3 | 29 | 20 |
| frontend | 50 | 3 | 18 | 27 | 2 | 12 | 10 |

- Fix-now proposals (safe, non-major, production): **30** packages across both projects.
- Everything else is accepted with an owner/date or deferred to the Next-16 memo.
- `sqlite3` (high, direct, prod) and the `tar`/`node-gyp` chain need semver-major upgrades.
- `next` and `postcss` are the two moderate production packages behind the Next-16 memo.
- Suites were not re-run because nothing changed; the L1 record remains jest 26/84 and bun 42.

## Method and limits

- **Coverage:** every `vulnerabilities` entry in both full audits is one row (50 + 50).
- **Direct/transitive:** npm's `isDirect` flag.
- **Prod/dev:** a package is *prod* when it also appears in the `--omit=dev` audit.
- **Reachability:** package-role classification (runtime / build / dev), not a call-graph proof.
  Runtime rows still require manual confirmation before a “reachable” claim.
- **Fix:** `safe` = npm reports a non-major fix; `major` = semver-major only; `none` = no fix.
- **Decision rule:** prod + safe non-major → fix now (approval); dev-only → accept; major-only or
  no-fix prod → accept with owner/date; `next`/`postcss` → defer to the memo.

## Backend (50)

| Package | Sev | Direct | Prod | Reachability | Fix | Decision | Advisory |
|---|---|---|---|---|---|---|---|
| `cross-spawn` | critical | transitive | dev | build/install-time | safe | accept (dev-only) | cross-spawn: Command injection on Windows when spawning batch files; cross-spawn: Argument injection on Window |
| `proxy-addr` | critical | transitive | prod | runtime (manual verify) | safe | fix now (needs install approval) | proxy-addr vulnerable to IP spoofing via IPv4-mapped IPv6 trust subnet |
| `tar` | critical | transitive | prod | build/install-time | major | accept (major-only; owner+date) | node-tar Vulnerable to Arbitrary File Creation/Overwrite via Hardlink Path Traversal; node-tar is Vulnerable t |
| `axios` | high | transitive | prod | runtime (manual verify) | safe | fix now (needs install approval) | Axios has a NO_PROXY Hostname Normalization Bypass that Leads to SSRF; Axios: Authentication Bypass via Protot |
| `body-parser` | high | transitive | prod | runtime (manual verify) | safe | fix now (needs install approval) | body-parser is vulnerable to denial of service when url encoding is used; body-parser vulnerable to denial of  |
| `brace-expansion` | high | transitive | prod | build/install-time | safe | fix now (needs install approval) | brace-expansion Regular Expression Denial of Service vulnerability; brace-expansion: Zero-step sequence causes |
| `browserslist` | high | transitive | dev | build/install-time | safe | accept (dev-only) | Browserslist: Unbounded memory growth (no cache eviction) via distinct query results, leading to eventual OOM; |
| `cacache` | high | transitive | prod | build/install-time | major | accept (major-only; owner+date) | direct advisory |
| `engine.io` | high | transitive | prod | runtime (manual verify) | safe | fix now (needs install approval) | Socket.IO: Engine.IO Polling Transport Connection Exhaustion; Socket.IO: Engine.IO WebTransport SID DoS; Socke |
| `form-data` | high | transitive | prod | runtime (manual verify) | safe | fix now (needs install approval) | form-data: CRLF injection in form-data via unescaped multipart field names and filenames |
| `glob` | high | transitive | prod | build/install-time | major | accept (major-only; owner+date) | glob CLI: Command injection via -c/--cmd executes matches with shell:true; Glob: AbortSignal cancellation bypa |
| `ip-address` | high | transitive | prod | unknown — manual review | safe | fix now (needs install approval) | ip-address has XSS in Address6 HTML-emitting methods; ip-address: Address4 decodes leading-zero octets as deci |
| `js-yaml` | high | transitive | dev | build/install-time | safe | accept (dev-only) | js-yaml has prototype pollution in merge (<<); JS-YAML: Quadratic-complexity DoS in merge key handling via rep |
| `jws` | high | transitive | prod | runtime (manual verify) | safe | fix now (needs install approval) | auth0/node-jws Improperly Verifies HMAC Signature |
| `minimatch` | high | transitive | prod | build/install-time | safe | fix now (needs install approval) | minimatch has a ReDoS via repeated wildcards with non-matching literal in pattern; minimatch has a ReDoS via r |
| `multer` | high | direct | prod | runtime (manual verify) | safe | fix now (needs install approval) | Multer vulnerable to Denial of Service via unhandled exception from malformed request; Multer vulnerable to De |
| `node-gyp` | high | transitive | prod | build/install-time | major | accept (major-only; owner+date) | direct advisory |
| `path-to-regexp` | high | transitive | prod | runtime (manual verify) | safe | fix now (needs install approval) | path-to-regexp vulnerable to Denial of Service via sequential optional groups; path-to-regexp vulnerable to Re |
| `picomatch` | high | transitive | dev | build/install-time | safe | accept (dev-only) | Picomatch: Method Injection in POSIX Character Classes causes incorrect Glob Matching; Picomatch: Method Injec |
| `socket.io-parser` | high | transitive | prod | runtime (manual verify) | safe | fix now (needs install approval) | socket.io allows an unbounded number of binary attachments; Socket.IO: Zero-attachment Memory Exhaustion |
| `sqlite3` | high | direct | prod | runtime (manual verify) | major | accept (major-only; owner+date) | direct advisory |
| `tar-fs` | high | transitive | prod | build/install-time | safe | fix now (needs install approval) | tar-fs has a symlink validation bypass if destination directory is predictable with a specific tarball |
| `ws` | high | transitive | prod | runtime (manual verify) | safe | fix now (needs install approval) | ws: Uninitialized memory disclosure; ws: Memory exhaustion DoS from tiny fragments and data chunks; ws: Memory |
| `@jest/core` | moderate | transitive | dev | dev/test — not deployed | major | accept (dev-only) | direct advisory |
| `@jest/expect` | moderate | transitive | dev | dev/test — not deployed | major | accept (dev-only) | direct advisory |
| `@jest/globals` | moderate | transitive | dev | dev/test — not deployed | major | accept (dev-only) | direct advisory |
| `@jest/reporters` | moderate | transitive | dev | dev/test — not deployed | major | accept (dev-only) | direct advisory |
| `@jest/transform` | moderate | transitive | dev | dev/test — not deployed | major | accept (dev-only) | direct advisory |
| `@npmcli/move-file` | moderate | transitive | prod | build/install-time | safe | fix now (needs install approval) | direct advisory |
| `babel-jest` | moderate | transitive | dev | dev/test — not deployed | major | accept (dev-only) | direct advisory |
| `babel-plugin-istanbul` | moderate | transitive | dev | dev/test — not deployed | major | accept (dev-only) | direct advisory |
| `engine.io-client` | moderate | transitive | prod | runtime (manual verify) | safe | fix now (needs install approval) | direct advisory |
| `follow-redirects` | moderate | transitive | prod | runtime (manual verify) | safe | fix now (needs install approval) | follow-redirects leaks Custom Authentication Headers to Cross-Domain Redirect Targets |
| `jest` | moderate | direct | dev | dev/test — not deployed | major | accept (dev-only) | direct advisory |
| `jest-circus` | moderate | transitive | dev | dev/test — not deployed | major | accept (dev-only) | direct advisory |
| `jest-cli` | moderate | transitive | dev | dev/test — not deployed | major | accept (dev-only) | direct advisory |
| `jest-config` | moderate | transitive | dev | dev/test — not deployed | major | accept (dev-only) | direct advisory |
| `jest-resolve-dependencies` | moderate | transitive | dev | dev/test — not deployed | major | accept (dev-only) | direct advisory |
| `jest-runner` | moderate | transitive | dev | dev/test — not deployed | major | accept (dev-only) | direct advisory |
| `jest-runtime` | moderate | transitive | dev | dev/test — not deployed | major | accept (dev-only) | direct advisory |
| `jest-snapshot` | moderate | transitive | dev | dev/test — not deployed | major | accept (dev-only) | direct advisory |
| `make-fetch-happen` | moderate | transitive | prod | build/install-time | major | accept (major-only; owner+date) | direct advisory |
| `qs` | moderate | transitive | prod | runtime (manual verify) | safe | fix now (needs install approval) | qs's arrayLimit bypass in comma parsing allows denial of service; qs's arrayLimit bypass in its bracket notati |
| `rimraf` | moderate | transitive | prod | build/install-time | major | accept (major-only; owner+date) | direct advisory |
| `socket.io-adapter` | moderate | transitive | prod | runtime (manual verify) | safe | fix now (needs install approval) | direct advisory |
| `socks` | moderate | transitive | prod | build/install-time | safe | fix now (needs install approval) | direct advisory |
| `test-exclude` | moderate | transitive | dev | dev/test — not deployed | major | accept (dev-only) | direct advisory |
| `@babel/core` | low | transitive | dev | dev/test — not deployed | safe | accept (dev-only) | @babel/core: Arbitrary File Read via sourceMappingURL Comment |
| `@tootallnate/once` | low | transitive | prod | build/install-time | major | accept (major-only; owner+date) | @tootallnate/once vulnerable to Incorrect Control Flow Scoping |
| `http-proxy-agent` | low | transitive | prod | build/install-time | major | accept (major-only; owner+date) | direct advisory |

## Frontend (50)

| Package | Sev | Direct | Prod | Reachability | Fix | Decision | Advisory |
|---|---|---|---|---|---|---|---|
| `cross-spawn` | critical | transitive | dev | build/install-time | safe | accept (dev-only) | cross-spawn: Command injection on Windows when spawning batch files; cross-spawn: Argument injection on Window |
| `protobufjs` | critical | transitive | prod | runtime (manual verify) | safe | fix now (needs install approval) | protobuf.js: Code injection through bytes field defaults in generated toObject code; protobuf.js: Denial of se |
| `tar` | critical | transitive | dev | build/install-time | safe | accept (dev-only) | node-tar Vulnerable to Arbitrary File Creation/Overwrite via Hardlink Path Traversal; node-tar is Vulnerable t |
| `axios` | high | direct | prod | runtime (manual verify) | safe | fix now (needs install approval) | Axios is vulnerable to DoS attack through lack of data size check; Axios has a NO_PROXY Hostname Normalization |
| `brace-expansion` | high | transitive | dev | build/install-time | safe | accept (dev-only) | brace-expansion Regular Expression Denial of Service vulnerability; brace-expansion Regular Expression Denial  |
| `browserslist` | high | transitive | dev | build/install-time | safe | accept (dev-only) | Browserslist: Unbounded memory growth (no cache eviction) via distinct query results, leading to eventual OOM; |
| `cypress` | high | direct | dev | dev/test — not deployed | safe | accept (dev-only) | direct advisory |
| `extract-zip` | high | transitive | dev | build/install-time | safe | accept (dev-only) | extract-zip unvalidated symlink path traversal; extract-zip allows arbitrary file writes through symlink archi |
| `flatted` | high | transitive | dev | runtime (manual verify) | safe | accept (dev-only) | flatted vulnerable to unbounded recursion DoS in parse() revive phase; Prototype Pollution via parse() in Node |
| `form-data` | high | transitive | prod | runtime (manual verify) | safe | fix now (needs install approval) | form-data: CRLF injection in form-data via unescaped multipart field names and filenames |
| `js-yaml` | high | transitive | dev | build/install-time | safe | accept (dev-only) | js-yaml has prototype pollution in merge (<<); JS-YAML: Quadratic-complexity DoS in merge key handling via rep |
| `lodash` | high | transitive | dev | runtime (manual verify) | safe | accept (dev-only) | lodash vulnerable to Code Injection via `_.template` imports key names; lodash vulnerable to prototype polluti |
| `minimatch` | high | transitive | dev | build/install-time | safe | accept (dev-only) | minimatch has a ReDoS via repeated wildcards with non-matching literal in pattern; minimatch has a ReDoS via r |
| `nanoid` | high | transitive | prod | runtime (manual verify) | safe | fix now (needs install approval) | nanoid: non-secure generators can loop indefinitely with negative size; nanoid: custom generators can loop ind |
| `picomatch` | high | transitive | dev | build/install-time | safe | accept (dev-only) | Picomatch: Method Injection in POSIX Character Classes causes incorrect Glob Matching; Picomatch: Method Injec |
| `postcss` | high | transitive | prod | build/install-time | major | defer (Next-16 memo) | PostCSS has XSS via Unescaped </style> in its CSS Stringify Output; PostCSS: Arbitrary file read and informati |
| `socket.io-parser` | high | transitive | prod | runtime (manual verify) | safe | fix now (needs install approval) | socket.io allows an unbounded number of binary attachments; Socket.IO: Zero-attachment Memory Exhaustion |
| `source-map-js` | high | transitive | prod | build/install-time | safe | fix now (needs install approval) | source-map-js allows event-loop denial of service through indexed source-map section offsets |
| `systeminformation` | high | transitive | dev | dev/test — not deployed | safe | accept (dev-only) | Systeminformation vulnerable to Linux command injection in networkInterfaces() via unsanitized NetworkManager  |
| `tmp` | high | transitive | dev | build/install-time | safe | accept (dev-only) | tmp has Path Traversal via unsanitized prefix/postfix that enables directory escape |
| `ws` | high | transitive | prod | runtime (manual verify) | safe | fix now (needs install approval) | ws: Uninitialized memory disclosure; ws: Memory exhaustion DoS from tiny fragments and data chunks; ws: Memory |
| `@cypress/request` | moderate | transitive | dev | dev/test — not deployed | safe | accept (dev-only) | direct advisory |
| `@humanfs/node` | moderate | transitive | dev | dev/test — not deployed | safe | accept (dev-only) | humanfs: Recursive copy follows symlinked files and copies data from outside the source tree |
| `@jest/core` | moderate | transitive | dev | dev/test — not deployed | safe | accept (dev-only) | direct advisory |
| `@jest/expect` | moderate | transitive | dev | dev/test — not deployed | safe | accept (dev-only) | direct advisory |
| `@jest/globals` | moderate | transitive | dev | dev/test — not deployed | safe | accept (dev-only) | direct advisory |
| `@jest/reporters` | moderate | transitive | dev | dev/test — not deployed | safe | accept (dev-only) | direct advisory |
| `@jest/transform` | moderate | transitive | dev | dev/test — not deployed | safe | accept (dev-only) | direct advisory |
| `@protobufjs/utf8` | moderate | transitive | prod | runtime (manual verify) | safe | fix now (needs install approval) | protobufjs has overlong UTF-8 decoding |
| `ajv` | moderate | transitive | dev | runtime (manual verify) | safe | accept (dev-only) | ajv has ReDoS when using `$data` option |
| `babel-jest` | moderate | transitive | dev | dev/test — not deployed | safe | accept (dev-only) | direct advisory |
| `babel-plugin-istanbul` | moderate | transitive | dev | dev/test — not deployed | safe | accept (dev-only) | direct advisory |
| `baseline-browser-mapping` | moderate | transitive | dev | build/install-time | safe | accept (dev-only) | baseline-browser-mapping process termination on invalid input causes denial of service |
| `engine.io-client` | moderate | transitive | prod | runtime (manual verify) | safe | fix now (needs install approval) | direct advisory |
| `follow-redirects` | moderate | transitive | prod | runtime (manual verify) | safe | fix now (needs install approval) | follow-redirects leaks Custom Authentication Headers to Cross-Domain Redirect Targets |
| `glob` | moderate | transitive | dev | build/install-time | safe | accept (dev-only) | Glob: AbortSignal cancellation bypass allows post-timeout filesystem traversal; Glob: Absolute `ignore` patter |
| `jest` | moderate | direct | dev | dev/test — not deployed | safe | accept (dev-only) | direct advisory |
| `jest-circus` | moderate | transitive | dev | dev/test — not deployed | safe | accept (dev-only) | direct advisory |
| `jest-cli` | moderate | transitive | dev | dev/test — not deployed | safe | accept (dev-only) | direct advisory |
| `jest-config` | moderate | transitive | dev | dev/test — not deployed | safe | accept (dev-only) | direct advisory |
| `jest-resolve-dependencies` | moderate | transitive | dev | dev/test — not deployed | safe | accept (dev-only) | direct advisory |
| `jest-runner` | moderate | transitive | dev | dev/test — not deployed | safe | accept (dev-only) | direct advisory |
| `jest-runtime` | moderate | transitive | dev | dev/test — not deployed | safe | accept (dev-only) | direct advisory |
| `jest-snapshot` | moderate | transitive | dev | dev/test — not deployed | safe | accept (dev-only) | direct advisory |
| `next` | moderate | direct | prod | runtime (manual verify) | major | defer (Next-16 memo) | direct advisory |
| `qs` | moderate | transitive | dev | runtime (manual verify) | safe | accept (dev-only) | qs has a remotely triggerable DoS: qs.stringify crashes with TypeError on null/undefined entries in comma-form |
| `test-exclude` | moderate | transitive | dev | dev/test — not deployed | safe | accept (dev-only) | direct advisory |
| `uuid` | moderate | transitive | dev | runtime (manual verify) | safe | accept (dev-only) | uuid: Missing buffer bounds check in v3/v5/v6 when buf is provided |
| `@babel/core` | low | transitive | dev | dev/test — not deployed | safe | accept (dev-only) | @babel/core: Arbitrary File Read via sourceMappingURL Comment |
| `@eslint/plugin-kit` | low | transitive | dev | dev/test — not deployed | safe | accept (dev-only) | @eslint/plugin-kit is vulnerable to Regular Expression Denial of Service attacks through ConfigCommentParser |

## Accepted-risk register

Rows are accepted **only** where no safe non-major fix exists or the package is dev/test only.
Owner **human/ops**, decided **2026-12-09**, review **2027-01-09** (or earlier if a CVE escalates).

| Project | Package | Sev | Prod? | Reason | Owner | Date | Review |
|---|---|---|---|---|---|---|---|
| backend | `cross-spawn` | critical | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `tar` | critical | yes | major-only upgrade | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `browserslist` | high | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `cacache` | high | yes | major-only upgrade | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `glob` | high | yes | major-only upgrade | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `js-yaml` | high | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `node-gyp` | high | yes | major-only upgrade | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `picomatch` | high | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `sqlite3` | high | yes | major-only upgrade | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `@jest/core` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `@jest/expect` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `@jest/globals` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `@jest/reporters` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `@jest/transform` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `babel-jest` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `babel-plugin-istanbul` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `jest` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `jest-circus` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `jest-cli` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `jest-config` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `jest-resolve-dependencies` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `jest-runner` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `jest-runtime` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `jest-snapshot` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `make-fetch-happen` | moderate | yes | major-only upgrade | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `rimraf` | moderate | yes | major-only upgrade | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `test-exclude` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `@babel/core` | low | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `@tootallnate/once` | low | yes | major-only upgrade | human/ops | 2026-12-09 | 2027-01-09 |
| backend | `http-proxy-agent` | low | yes | major-only upgrade | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `cross-spawn` | critical | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `tar` | critical | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `brace-expansion` | high | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `browserslist` | high | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `cypress` | high | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `extract-zip` | high | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `flatted` | high | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `js-yaml` | high | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `lodash` | high | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `minimatch` | high | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `picomatch` | high | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `systeminformation` | high | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `tmp` | high | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `@cypress/request` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `@humanfs/node` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `@jest/core` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `@jest/expect` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `@jest/globals` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `@jest/reporters` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `@jest/transform` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `ajv` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `babel-jest` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `babel-plugin-istanbul` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `baseline-browser-mapping` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `glob` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `jest` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `jest-circus` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `jest-cli` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `jest-config` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `jest-resolve-dependencies` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `jest-runner` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `jest-runtime` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `jest-snapshot` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `qs` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `test-exclude` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `uuid` | moderate | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `@babel/core` | low | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |
| frontend | `@eslint/plugin-kit` | low | no | dev/test only | human/ops | 2026-12-09 | 2027-01-09 |

## Next-16 memo (no upgrade performed)

| Question | Assessment |
|---|---|
| Why consider 16.x | Clears the `next` moderate advisory and the bundled `postcss`/`source-map-js` line; 15.x remains patched for the RSC issue but not these. |
| Benefit | Removes two production moderate advisories and simplifies future audit triage. |
| Breakage risk | Major: App Router/RSC and caching semantics, React 19 peer ranges, middleware and image config; the 27-route build and 26 jest suites would need re-verification. |
| Effort | M–L: bump `next`/`eslint-config-next`, regenerate lockfile, run build + jest + a manual loopback smoke; no data migration. |
| Decision | **Not now.** Keep 15.5.29, track with the accepted-risk register, revisit after the first pilot. |

## Decisions needed from the human

1. Approve one `npm audit fix` pass (non-major only) in `backend/` and `frontend/`; suites must stay
   green before the changes are accepted.
2. Approve or reject the semver-major items (`sqlite3`, `tar`/`node-gyp`, Next 16) as separate work.
3. Confirm the accepted-risk review date (default 2027-01-09).

## H76 remediation (2026-12-14)

Fresh audit 2026-12-14 reproduced H51 exactly (50 + 50, fix-now 30).
Non-major `npm audit fix` applied in two groups (backend, then frontend;
jest 87/27 + bun 42 after backend, frontend build after a type-only
`jest.config.ts` fix): backend 50→26, frontend 50→23, both `package.json`
unchanged, no major bumps. Applied fix-now 29/30 (backend `minimatch`
reclassified major-chain deferred). The 2 previously unaccounted items
(`next`, `postcss`) are now registered. Canonical register is now machine
readable: `fireflow_accepted_risks.json` (49 entries, owner human/ops,
expiry 2027-01-14) guarded by `scripts/dev/check_ff_accepted_risks.py`
(rule SEC-01); snapshot `ff_audit_snapshot.json`; detail and the human
commit plan in `h76_fireflow_remediation.md`. The H51 table above is
superseded for remaining advisories.
