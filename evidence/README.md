# Submission evidence

Operating mode: **simulated CPU temperature, 45–99 °C**. No physical CPU measurements are claimed.

Screenshots captured on **11 December 2026**. All measurement timestamps below are UTC.

| File | Content | Observed result |
|---|---|---|
| [01-docker-services.png](01-docker-services.png) | Three running receiver services; MySQL healthy | Verified; capture time 07:37:30 UTC |
| [02-host-publishing.png](02-host-publishing.png) | Cron entry and scheduled publication log | Verified; active cron and publications from 07:28 through 07:42 UTC |
| [03-mqtt-received.png](03-mqtt-received.png) | Duplicate of the container-state capture | Same service output as image 01 |
| [04-mysql-rows.png](04-mysql-rows.png) | Matching MySQL records | Verified; eight rows shown, including values matching the publication log |
| [05-two-minute-intervals.png](05-two-minute-intervals.png) | Multiple scheduled readings; intervals near 120 seconds | Verified; interval values of 119 and 120 seconds |
| [07-vm-network.png](07-vm-network.png) | Receiver operating system and virtualization | Ubuntu 26.04.1 LTS, x86-64 architecture and VirtualBox |

## Verified matching records

The host publication log and MySQL rows show the same source, timestamp and temperature. For example:

| Source | Measurement time (UTC) | Temperature (C) |
|---|---|---:|
| `ak12isst-simulated` | `2026-12-11 07:38:02.000427` | 98.57 |
| `ak12isst-simulated` | `2026-12-11 07:40:01.324576` | 47.84 |
| `ak12isst-simulated` | `2026-12-11 07:42:01.449713` | 59.60 |
