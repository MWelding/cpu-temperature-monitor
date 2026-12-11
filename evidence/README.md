# Submission evidence

Operating mode: **simulated CPU temperature, 45–99 °C**. No physical CPU measurements are claimed.

Capture procedure: [docs/EVIDENCE.md](../docs/EVIDENCE.md).

Evidence reviewed on **11 December 2026**. The images below are actual supplied captures. Review results are limited to what is visible in each image.

| File | Purpose | Status |
|---|---|---|
| [01-docker-services.png](01-docker-services.png) | Three running receiver services; MySQL healthy | Verified; capture time 07:37:30 UTC |
| [02-host-publishing.png](02-host-publishing.png) | Cron entry and scheduled publication log | Verified; active cron and publications from 07:28 through 07:42 UTC |
| [03-mqtt-received.png](03-mqtt-received.png) | MQTT topic and matching received messages | Replacement required: image duplicates the container-state capture; no MQTT topic/messages visible |
| [04-mysql-rows.png](04-mysql-rows.png) | Matching MySQL records | Verified; eight rows shown, including values matching the publication log |
| [05-two-minute-intervals.png](05-two-minute-intervals.png) | Multiple scheduled readings; intervals near 120 seconds | Verified; interval values of 119 and 120 seconds |
| `06-vm-settings.png` | Receiver VM resources and network settings; 06a/06b accepted | Not supplied; recommended for VM setup criterion |
| [07-vm-network.png](07-vm-network.png) | Receiver OS and actual network address | Partial: Ubuntu 26.04.1 LTS and VirtualBox visible; IP output is cropped out |

MySQL Workbench evidence was omitted at the author's request. Terminal SQL captures provide the database and interval evidence.

## Verified matching records

The host publication log and MySQL rows show the same source, timestamp and temperature. For example:

| Source | Measurement time (UTC) | Temperature (C) |
|---|---|---:|
| `ak12isst-simulated` | `2026-12-11 07:38:02.000427` | 98.57 |
| `ak12isst-simulated` | `2026-12-11 07:40:01.324576` | 47.84 |
| `ak12isst-simulated` | `2026-12-11 07:42:01.449713` | 59.60 |

Required follow-up: replace screenshot 03 with a live topic-subscription capture. See [the capture procedure](../docs/EVIDENCE.md). Evidence is not marked complete until that image is reviewed.
