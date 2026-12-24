# banned-account-misdiagnosis-guard

A small shell that classifies a platform login/API failure by its error
semantics before anyone acts on it — so an account ban is never
misdiagnosed as a device, signature, or network problem. The verdict
names not only the category but also the next action and the actions
that are forbidden for that category (for a ban: do not ask the user
to clear devices, do not retry the login loop, do not switch networks
and retry).

## Where the idea comes from

An account on a chat platform stopped working, and the failure was
first read as a device-signature rejection. The user was asked to
clear registered devices and retry; nothing changed. Reading the
actual error code afterwards showed the account itself had been
banned — every device step had been wasted motion, and worse, it had
spent the user's time on a path that could never work. The lesson
distilled here: classify the error semantics first, and when ban
wording is present, forbid the device/network retry path outright
instead of merely labelling the failure.

## Design notes

- Pure functions only (`src/core.py`); the CLI is a thin IO shell.
- Ban markers outrank device and network markers: mixed messages
  ("account banned, unrecognized device") are exactly where
  misdiagnosis happens, so precedence is the core rule.
- The output names forbidden next actions, not just a label — the
  expensive failure mode is a wrong human action, not a wrong tag.
- `unknown` means investigate before acting; it never defaults to a
  device problem.
- Boundary: this shell judges error semantics and the next human
  action. It does not manage account lifecycle state (suspend / cool
  down / restore decisions belong to a different tool).
- Shell only: structure, configuration shape, and pure verdict
  functions. No platform client, no credentials, no real records.

## Usage

```bash
python3 -m src.cli record.json
```

Example `record.json` shape (invented values):

```json
{
  "message": "Account banned. Device signature could not be verified.",
  "http_status": 403,
  "error_code": "ACCOUNT_BANNED"
}
```

Categories: `account_banned`, `device_rejected`, `network_blocked`,
`quota_exhausted`, `auth_failed`, `unknown`. Exit codes: `2`
account_banned, `1` unknown, `0` other known categories. The result
is printed as JSON including `next_action`, `forbidden_actions`,
`retry_allowed`, and a `misdiagnosis_risk` flag that is true when ban
wording coexists with device/network wording.

## Tests

```bash
python3 -m unittest discover -s test -v
```

## License

MIT. See `LICENSE`.
