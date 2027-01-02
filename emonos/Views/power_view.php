<?php global $path; ?>
<h3><?php echo tr("Power"); ?></h3>
<p><button class="btn btn-warning" data-do="reboot"><?php echo tr("Reboot"); ?></button>
<button class="btn btn-danger" data-do="shutdown"><?php echo tr("Shut down"); ?></button></p>
<p><?php echo tr("Restart a container:"); ?>
<?php foreach (array('web', 'db', 'redis', 'mqtt') as $s) { ?>
<button class="btn btn-secondary" data-do="restart-app" data-service="<?php echo $s; ?>"><?php echo $s; ?></button>
<?php } ?></p>
<div id="emonos-result"></div>
<script>
var path = "<?php echo $path; ?>";
$("[data-do]").click(function () {
    var what = $(this).data("do");
    if (!confirm("Confirm: " + what)) return;
    $.ajax({url: path + "emonos/do/" + what, method: "POST", data: {service: $(this).data("service")},
        headers: {"X-Requested-With": "XMLHttpRequest"}, dataType: "json",
        success: function (d) { $("#emonos-result").text(d.success ? "Done." : "Failed: " + d.message); }});
});
</script>
