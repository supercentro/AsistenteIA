## ADDED Requirements

### Requirement: Process-inspection helpers of the end-to-end tests tolerate a descriptor that closes while it is read
The helper that lists the files a server process holds open (`open_fds_in` in `backend/tests/server_support.py`) SHALL report the files of the given directory that the process holds open, deleted ones included, SHALL skip a descriptor that is closed between the listing of `/proc/<pid>/fd` and the read of its link, and SHALL NOT hide the absence of the process directory.

#### Scenario: A held file is reported
- **WHEN** the process holds a file of the directory open, also after the file was deleted
- **THEN** the helper returns it

#### Scenario: A descriptor closes during the walk
- **WHEN** the link of one descriptor disappears after being listed and before being read
- **THEN** the helper skips it, does not raise, and still reports the other held files

#### Scenario: The process is gone
- **WHEN** the process directory does not exist
- **THEN** the helper raises `FileNotFoundError`
