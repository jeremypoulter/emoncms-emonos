<?php global $path; ?>
<h3><?php echo tr("EmonOS system"); ?></h3>
<div id="emonos-unavailable" class="alert alert-warning" style="display:none"><?php echo tr("The EmonOS supervisor is not reachable."); ?></div>
<table class="table table-sm" id="emonos-info"></table>
<h4><?php echo tr("Application"); ?></h4>
<table class="table table-sm" id="emonos-app"></table>
<script>
var path = "<?php echo $path; ?>";
function row(k, v) { return $("<tr>").append($("<th>").text(k), $("<td>").text(v)); }
$.getJSON(path + "emonos/status", function (d) {
    if (!d.available) { $("#emonos-unavailable").show(); return; }
    var i = d["info"] || {};
    $("#emonos-info").empty().append(row("Hostname", i.hostname), row("OS", i.os), row("Kernel", i.kernel),
        row("Supervisor", i.supervisor), row("Uptime (s)", Math.round(i.uptime_s || 0)));
    var r = d["rauc.status"];
    if (r && !r.error) $("#emonos-info").append(row("Booted slot", r.booted));
    var a = d["app.status"];
    if (a && a.services) {
        $("#emonos-app").empty().append(row("Healthy", a.healthy ? "yes" : "no"));
        $.each(a.services, function (n, s) { $("#emonos-app").append(row(n, s.state + " / " + s.health)); });
    }
});
</script>
