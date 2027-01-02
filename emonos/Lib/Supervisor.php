<?php
// EmonOS supervisor client. Speaks JSON over HTTP on a Unix socket; never runs host commands.
defined('EMONCMS_EXEC') or define('EMONCMS_EXEC', true);

class SupervisorError extends Exception {}

class Supervisor
{
    const API = "v1";
    private $socket;
    private $transport;
    private $operations = null;

    /**
     * @param string $socket path of the supervisor socket
     * @param callable|null $transport fn(string $method, string $path, ?array $body): array [status, decoded] (tests inject one)
     */
    public function __construct($socket = null, $transport = null)
    {
        // EMONOS_SUPERVISOR_SOCKET lets tests point at a fake supervisor.
        $this->socket = $socket ?: (getenv("EMONOS_SUPERVISOR_SOCKET") ?: "/run/emonos/supervisor.sock");
        $this->transport = $transport ?: array($this, 'curl_transport');
    }

    private function curl_transport($method, $path, $body)
    {
        $ch = curl_init("http://localhost" . $path);
        curl_setopt($ch, CURLOPT_UNIX_SOCKET_PATH, $this->socket);
        curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
        curl_setopt($ch, CURLOPT_TIMEOUT, 20);
        if ($method === "POST") {
            curl_setopt($ch, CURLOPT_POST, true);
            curl_setopt($ch, CURLOPT_POSTFIELDS, json_encode($body ? $body : new stdClass()));
            // Writes are authorised by the supervisor re-checking this admin session with emoncms.
            $headers = array("Content-Type: application/json");
            if (!empty($_SERVER['HTTP_COOKIE'])) $headers[] = "X-Emoncms-Cookie: " . $_SERVER['HTTP_COOKIE'];
            curl_setopt($ch, CURLOPT_HTTPHEADER, $headers);
        }
        $raw = curl_exec($ch);
        $status = curl_getinfo($ch, CURLINFO_RESPONSE_CODE);
        curl_close($ch);
        if ($raw === false) throw new SupervisorError("supervisor unreachable");
        return array($status, json_decode($raw, true));
    }

    /** Operation names the supervisor offers; empty when unreachable. */
    public function operations()
    {
        if ($this->operations === null) {
            try {
                list($status, $data) = call_user_func($this->transport, "GET", "/" . self::API . "/operations", null);
                $this->operations = ($status == 200 && isset($data['operations'])) ? $data['operations'] : array();
            } catch (SupervisorError $e) {
                $this->operations = array();
            }
        }
        return $this->operations;
    }

    public function available()
    {
        return count($this->operations()) > 0;
    }

    public function has($name)
    {
        return in_array($name, $this->operations(), true);
    }

    /** Call an operation; returns its result or throws SupervisorError. */
    public function call($name, $params = array())
    {
        list($status, $data) = call_user_func($this->transport, "POST", "/" . self::API . "/operations/" . rawurlencode($name), $params);
        if ($status != 200 || !isset($data['result'])) {
            $msg = is_array($data) && isset($data['error']) ? $data['error'] : "HTTP $status";
            throw new SupervisorError($msg);
        }
        return $data['result'];
    }
}
