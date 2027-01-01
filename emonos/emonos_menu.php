<?php
global $session;
if ($session["write"] && $session["admin"]) {
    $menu['setup']['l2']['emonos'] = array(
        'name' => tr("EmonOS"),
        'href' => 'emonos',
        'default' => 'emonos/info',
        'icon' => 'tasks',
        'order' => 14,
        'l3' => array(
            'info' => array('name' => tr("System"), 'href' => 'emonos/info', 'order' => 1, 'icon' => 'input'),
            'power' => array('name' => tr("Power"), 'href' => 'emonos/power', 'order' => 2, 'icon' => 'input'),
        ),
    );
}
