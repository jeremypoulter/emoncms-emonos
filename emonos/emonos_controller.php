<?php
// no direct access
defined('EMONCMS_EXEC') or die('Restricted access');

function emonos_controller()
{
    global $session, $route;

    // Asked by the supervisor (loopback) to validate a forwarded cookie: emoncms has already
    // built $session from it, so just report whether it is an admin session.
    if ($route->action == 'session') {
        $route->format = 'json';
        return array('admin' => (bool) ($session['write'] && $session['admin']));
    }

    if (!$session['write'] || !$session['admin']) {
        return array('content' => '', 'reauth' => true);
    }
    require_once "Modules/emonos/Lib/Supervisor.php";
    $sup = new Supervisor();

    // JSON proxy for the page scripts: read operations only, fixed allow-list.
    if ($route->action == 'status') {
        $route->format = 'json';
        $out = array('available' => $sup->available());
        foreach (array('info', 'rauc.status', 'services.status', 'app.status', 'app.monitor') as $op) {
            if ($sup->has($op)) {
                try { $out[$op] = $sup->call($op); } catch (SupervisorError $e) { $out[$op] = array('error' => $e->getMessage()); }
            }
        }
        return $out;
    }

    // Power actions: POST only, fixed operations.
    if ($route->action == 'do' && $_SERVER['REQUEST_METHOD'] === 'POST') {
        $route->format = 'json';
        // CSRF guard: a cross-site form post cannot set this header without a CORS preflight.
        if (!isset($_SERVER['HTTP_X_REQUESTED_WITH']) || $_SERVER['HTTP_X_REQUESTED_WITH'] !== 'XMLHttpRequest') {
            return array('success' => false, 'message' => 'missing X-Requested-With header');
        }
        $map = array('reboot' => 'system.reboot', 'shutdown' => 'system.shutdown', 'restart-app' => 'app.restart');
        $what = $route->subaction;
        if (!isset($map[$what]) || !$sup->has($map[$what])) return array('success' => false, 'message' => 'not available');
        $params = array();
        if ($what == 'restart-app') $params['service'] = post('service');
        // Release the session lock: the supervisor re-checks this session with emoncms during the call below.
        if (session_status() === PHP_SESSION_ACTIVE) session_write_close();
        try {
            return array('success' => true, 'result' => $sup->call($map[$what], $params));
        } catch (SupervisorError $e) {
            return array('success' => false, 'message' => $e->getMessage());
        }
    }

    if ($route->action == 'info' || $route->action == '') {
        $route->format = 'html';
        return view("Modules/emonos/Views/info_view.php", array());
    }
    if ($route->action == 'power') {
        $route->format = 'html';
        return view("Modules/emonos/Views/power_view.php", array());
    }
    return array('content' => '#UNDEFINED#');
}
