# Security Threat Model — Version 2

This revision corrects the rejected report. The fabricated CVE-2026-78679 citation is deleted; no CVE is claimed. Weak sources are replaced by official Python documentation, OWASP guidance, and official Git documentation. The full threat table, mitigations, named tests, and eight-round checklist are retained. No test is claimed to have been executed.

## 1. Scope and trust boundary

The CLI is a local, single-machine tool that reads and writes local files, optionally uses SQLite, and may invoke a fixed set of external commands. It has no network service. The primary attacker controls CLI arguments, file paths, file contents, environment variables, or files in a shared working directory. Trusted inputs are internal constants and values generated after validation; untrusted inputs include `sys.argv`, environment variables, filenames, JSON contents, database cell values, and user-supplied files.

The security objective is integrity and predictable behavior. Untrusted input must not read or write outside the intended scope, inject commands or SQL, cause unbounded resource use, or coerce code execution. A user who can already run arbitrary shell commands is outside scope.

## 2. Threat table (attacks 1–20)

| # | Attack | Entry point | Control |
|---|--------|-------------|---------|
| 1 | Argument injection | `sys.argv` | Parser allowlist; `--end-of-options` |
| 2 | Path traversal | Filename | Resolve and parent-check |
| 3 | Symlink escape | Workspace link | `realpath` after resolve |
| 4 | Shell injection | Built command | `shell=False`; no shell |
| 5 | Argument injection into child | Filename to Git | `--end-of-options` before path |
| 6 | SQL injection | Concatenated query | Parameterized queries |
| 7 | SQLite parsing hazard | Untrusted database | Reject foreign databases |
| 8 | Unsafe deserialization | `pickle`/`eval` | Never parse foreign bytes |
| 9 | Path-too-long / NUL byte | Filename | Reject NUL and limits |
| 10 | TOCTOU | Check/open race | Restricted directory |
| 11 | Symlink swap | Directory change | Resolve full prefix |
| 12 | Zip-slip | Archive member | Validate target after join |
| 13 | ReDoS | Regex or input | Stdlib `re`; bounds |
| 14 | Nested-structure exhaustion | JSON/archive | Stream and limit |
| 15 | Duplicate-key overwrite | JSON mapping | Reject duplicates |
| 16 | Environment injection | `PATH`, `PYTHON*`, `LD_*` | Explicit environment allowlist |
| 17 | `.git`/`.env` exposure | Shared directory | Deny sensitive names |
| 18 | World-writable output | Output file/dir | Restrictive permissions |
| 19 | Hard-link race | Existing hard link | Compare device/inode |
| 20 | Dependency substitution | `pip install` | Stdlib-only build |

## 3. Command execution

The CLI must not build shell commands from user input. The Python documentation states that subprocess “will not implicitly choose to call a system shell” and that all characters can safely be passed when the shell is not invoked; with `shell=True`, quoting becomes the application’s responsibility [1]. OWASP’s primary recommendation is to avoid calling OS commands directly and use built-in functions [3]. Use `subprocess.run(argv, shell=False, check=True, capture_output=True, text=True)` with a fixed executable and validated argument list.

If a shell command cannot be avoided, validate both command and arguments. OWASP requires command-level allowlisting and positive argument validation, including allowlist regular expressions [3]. For path arguments forwarded to Git, insert `--end-of-options` before the path. The Git documentation says it can be used when a command cannot use `--` to separate revisions and paths, and that scripts handling random user input should make argument roles explicit [5]. The CLI parser must reject unknown options and use `--` before operands.

## 4. Files, archives, and races

Prevent path traversal by constructing a trusted base with `pathlib.Path`, resolving it, joining only validated components, resolving the result, and rejecting any candidate outside the base. OWASP advises accepting only known-good input rather than sanitizing, and keeping the application in control of most path components [4]. Resolve after joining, compare the real path, and do not rely on lexical checks.

Reject NUL bytes, absolute paths, and `..` before joining. Archive extraction must compute the target after `Path.joinpath`, resolve it, and abort the whole operation on escape. A pre-check cannot eliminate TOCTOU; restrict the directory and use `os.replace` with a temporary file. Detect hard links by comparing device and inode after resolution.

## 5. Database and data parsing

Never build SQL with f-strings, `%`, or concatenation. The sqlite3 documentation warns that string operations used to assemble queries “are vulnerable to SQL injection attacks” and recommends DB-API parameter substitution [2]. Use `cursor.execute("SELECT 1 FROM t WHERE name = ?", (name,))` with qmark placeholders, or named placeholders with a mapping. Bind data only; identifiers such as table and column names must come from an internal allowlist.

Open only databases created by the CLI in its data directory. SQLite files are not a safe untrusted deserialization format. Never use `pickle`, `marshal`, `eval`, `exec`, or template execution on foreign data. The stdlib supplies `json`, `csv`, `configparser`, `argparse`, `hashlib`, `secrets`, `tempfile`, `pathlib`, `subprocess`, and `sqlite3`.

## 6. Stdlib-only equivalents and hash correction

BLAKE3 is **not** in the Python standard library. `hashlib` documents SHA-224, SHA-256, SHA-384, SHA-512, SHA-3, SHA-1, MD5, and the always-present `sha256()` [6]. The zero-dependency build must use `hashlib.sha256(data).hexdigest()`. `hashlib.blake2b` or `hashlib.blake2s` may be used for BLAKE2, but BLAKE3 requires a third-party package and is not acceptable here.

Third-party `ijson` and `regex` are removed. Incremental JSON can use `json.loads` on bounded chunks or `json.JSONDecoder.raw_decode` for a single object. Line-oriented JSON can be parsed one line at a time. This is less flexible than `ijson`, so tests must enforce maximum line length and total bytes. Pattern matching uses stdlib `re`. Restrict patterns to fixed alternatives, anchored matches, and short inputs; abort when a stated CPU budget is exceeded. No test result is claimed.

## 7. Environment, permissions, and output

The CLI must not rely on `PYTHONSTARTUP` or other variables that can alter interpreter startup. Use an explicit environment allowlist and do not forward the entire parent environment to subprocesses. Do not read, write, or disclose `.git`, `.env`, or credential files by default. Abort on a sensitive-content match without echoing the value.

Create sensitive files with `0o600` and sensitive directories with `0o700` where POSIX applies. Use `tempfile.TemporaryFile` or `NamedTemporaryFile` with `delete=True`. Apply the same resolved-base rule to output paths as to inputs.

## 8. Controls that are impractical for a zero-dependency Python CLI

These remain useful defense in depth but should be **optional hardening, not release blockers**:

- **seccomp filtering:** platform-specific and may break legitimate stdlib operations.
- **Removing `socket` via import hooks:** can break stdlib, debugging, and testing.
- **`python -S -E -P -I` in normal use:** `-I` restricts imports and may break legitimate workflows.
- **`strace`-based tests:** Linux-only and too noisy to gate a portable release.

These options may be recommended in packaging guidance or used for a separately packaged hardened mode.

## 9. Named tests

`test_argument_injection_is_rejected`; `test_path_traversal_is_blocked_after_resolution`; `test_symlink_cannot_escape_base_directory`; `test_subprocess_uses_shell_false_with_list_argv`; `test_git_path_argument_is_separated_by_end_of_options`; `test_sql_injection_is_blocked_by_parameterization`; `test_sqlite_file_outside_data_directory_is_rejected`; `test_pickle_and_eval_are_not_used_on_untrusted_input`; `test_null_byte_and_absolute_path_are_rejected`; `test_concurrent_replacement_does_not_bypass_scope`; `test_archive_member_cannot_zip_slip`; `test_regex_input_is_bounded_to_prevent_redos`; `test_json_stream_respects_memory_budget`; `test_environment_variables_cannot_alter_interpreter_behavior`; `test_sensitive_file_names_are_not_disclosed`; `test_output_permissions_are_restrictive_by_default`; `test_hard_link_target_is_resolved_before_write`; `test_sha256_is_used_instead_of_blake3`; `test_no_third_party_imports_are_present`; `test_unknown_options_are_rejected_by_parser`.

## 10. Eight-round checklist

**Round 1 — Input trust:** classify every external input and state where validation occurs. **Round 2 — Argument parsing:** reject unknown options and forward `--end-of-options`. **Round 3 — Path handling:** resolve, parent-check, and reject symlink escapes. **Round 4 — Process execution:** use `shell=False`, a fixed executable, and validated argv. **Round 5 — Database access:** use parameter substitution and an identifier allowlist. **Round 6 — Parsing and resources:** enforce JSON, archive, regex, and file-size limits. **Round 7 — Environment and output:** control environment, restrict permissions, and avoid disclosing sensitive data. **Round 8 — Build reproducibility:** ship no third-party imports and use only `hashlib`.

## 11. Residual risk

The CLI cannot stop a user who already has arbitrary code execution. Residual risks are environment manipulation, platform-specific filesystem semantics, and compromise of an external tool. Acceptance requires a mapped mitigation for every threat, the complete named-test suite, and an unresolved high-severity exception in no release round. Fabricated CVEs, unverifiable URLs, and third-party dependencies must not be reintroduced.

## References

[1] https://docs.python.org/3/library/subprocess.html
> “Unlike some other popen functions, this library will not implicitly choose to call a system shell.”

[2] https://docs.python.org/3/library/sqlite3.html
> “beware of using Python’s string operations to assemble queries, as they are vulnerable to SQL injection attacks.”

[3] https://cheatsheetseries.owasp.org/cheatsheets/OS_Command_Injection_Defense_Cheat_Sheet.html
> “The primary defense is to avoid calling OS commands directly.”

[4] https://owasp.org/www-community/attacks/Path_Traversal
> “Validate the user’s input by only accepting known good – do not sanitize the data”

[5] https://git-scm.com/docs/gitcli
> “You can use `--end-of-options` for this”

[6] https://docs.python.org/3/library/hashlib.html
> “Constructors for hash algorithms that are always present in this module are ... sha256()”
