<?php
// Plain-PHP tests (no dependencies): php tests/run.php
define('EMONCMS_EXEC', true);
require __DIR__ . "/../emonos/Lib/Supervisor.php";
$fail = 0;
function check($name, $cond) { global $fail; echo ($cond ? "ok   " : "FAIL ") . $name . "\n"; if (!$cond) $fail++; }

$ok = new Supervisor("x", function ($m, $p, $b) {
    if ($m == "GET") return array(200, array("api" => "v1", "operations" => array("info", "system.reboot")));
    if ($p == "/v1/operations/info") return array(200, array("result" => array("hostname" => "emonos")));
    return array(403, array("error" => "forbidden"));
});
check("lists operations", $ok->has("info") && !$ok->has("network.scan"));
check("available", $ok->available());
$r = $ok->call("info");
check("call returns result", $r['hostname'] === "emonos");
try { $ok->call("system.reboot"); check("error thrown", false); }
catch (SupervisorError $e) { check("error carries message", $e->getMessage() === "forbidden"); }

$down = new Supervisor("x", function () { throw new SupervisorError("supervisor unreachable"); });
check("unreachable means unavailable", !$down->available() && !$down->has("info"));
exit($fail ? 1 : 0);
