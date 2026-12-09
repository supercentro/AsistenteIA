## Context

`settled(scene)` asserts, with `wait_until(..., timeout=5)`, that the server's temporary directory is empty and that the server holds no descriptor to a file inside it. `open_fds_in` walks `/proc/<pid>/fd` of a live, busy process, a listing that is not atomic: an entry can vanish before it is read.

## Decisions

- **D1. Catch `FileNotFoundError` around `os.readlink` only, and skip the entry.** A descriptor that closed during the walk is not retained, which is what the test wants to know. The listing itself (`iterdir`) stays outside the `try`: if `/proc/<pid>/fd` does not exist the server is gone and that must stay visible.
- **D2. Do not change `settled`, `wait_until` or the timeouts.** The poll already retries; once the helper stops raising, a descriptor that is about to close is simply seen as closed in a later iteration, or reported and retried until it closes. A real leak is still reported on every iteration and fails the test after 5 s.
- **D3. Keep the signature and the return value.** No other caller changes (`test_real_server.py` is the only one).
- **D4. Test with a real child process, not with a fake directory.** The helper is about `/proc`; a child that holds files gives the real links, and the race is reproduced by making the read of one link raise `FileNotFoundError` after the real read (the same exception the kernel gives for a closed descriptor). Linux only, like the tests that use the helper; the unit job of CI runs on Linux.

## Risks

- The skip could hide a leak if a descriptor were reported as missing while still open. `readlink` raises `FileNotFoundError` only when the descriptor is gone, so this does not happen; test (b) and the real-server test keep proving that held files are reported.
- Not a security change; no data, secret or permission is involved.
