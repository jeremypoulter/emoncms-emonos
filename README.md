# emoncms-emonos

emoncms module for EmonOS: admin and network pages backed by the EmonOS supervisor
([EmonOS #21](https://github.com/jeremypoulter/EmonOS/issues/21), [#38](https://github.com/jeremypoulter/EmonOS/issues/38)).
Design: see the EmonOS project notes. Install by symlinking `emonos/` into emoncms `Modules/`.
The module talks only to the supervisor socket (`/run/emonos/supervisor.sock`) and never runs host commands.
Test: `php tests/run.php`.
