# Sonar autowriter systemd source ordering fix — 2026-10-24

Actual VPS BS journal proves OnSuccess=spot-v4-dev-sonar-fresh.service fires after full BS success while the 5-minute BS timer immediately activates another ~10-minute BS run. The Sonar unit was originally After=spot-v4-unified-bs-v1.service; this held the Sonar start job behind the new BS run even after the source timestamp validator was repaired.

A first root deployment attempted to clear systemd After= dependency through a late drop-in (Git source PR #1588). Actual systemctl show still retained spot-v4-unified-bs-v1.service in After after daemon-reload; that attempted drop-in was automatically removed. A drop-in cannot reliably remove that original dependency from this unit graph.

This change edits the **complete existing static Sonar unit source** instead: use only local-fs.target ordering and remove BS service dependency. Retain the original explicit BS OnSuccess hook, no direct Internet, AF_UNIX-only, no capabilities, source-quality ExecCondition (improved in PR #1583), sole original historical root 9-file writer flock, no Telegram, 100s bound. Feed the original protected Micro UID980 latest.json via --micro-sonar-latest; the exact immutable original Sonar script refuses Micro evidence older than three minutes, so no fake Micro contribution.

Deployment requires exact Git pin and previous full unit backup, replacing only one root unit file, daemon-reload and verifying systemctl show After no longer lists BS. Actual manual Sonar writer exit0 and advancing FRESH original state and natural BS OnSuccess trigger are separate operational acceptance. No live orders and no global-IP production governor promotion.
