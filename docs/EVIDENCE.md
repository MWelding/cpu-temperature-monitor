# Evidence capture procedure

## Capture conditions

- Keep both machines running and connected.
- Keep the receiver services and remote cron entry active.
- Use simulation mode for this installation. The `-simulated` source and JSON flag must remain visible.
- Allow at least six minutes for three scheduled publications. Do not run `publisher.py` manually during capture.
- Use actual terminal output. Do not replace values, create sample screenshots, delete records or alter timestamps.
- Keep host names, commands, timestamps and results readable. Enlarge the terminal before capture.
- Do not display `.env`, the password retrieval output, or actual publisher configuration in a screenshot.

All timestamps in the publisher messages and verification queries are UTC. A local desktop clock may use another time zone.

## 1. Prepare the capture commands

The new receiver helper is read-only. Copy it and its SQL files from **Windows PowerShell** to the existing receiver:

```powershell
scp "C:\Users\ML\Downloads\ISST\scripts\evidence.sh" ml@10.152.33.191:/home/ml/ISST/scripts/
```

```powershell
scp -r "C:\Users\ML\Downloads\ISST\mysql\verification" ml@10.152.33.191:/home/ml/ISST/mysql/
```

No container rebuild or service restart is required. If reproducing from the complete repository, these files are already present.

## 2. Capture the required screenshots

Use the following filenames exactly. Capture MQTT messages first if you need to wait for new publications; capture the host log and database output immediately afterwards so matching values remain visible.

### 01-docker-services.png — receiver services

On the **receiver (`ml@ml`)**:

```bash
cd ~/ISST
sudo bash scripts/evidence.sh services
```

Show all three services: `mosquitto`, `mysql`, `subscriber`. MySQL must show `healthy`; the others must be running. Include the command, receiver identity and capture time.

### 02-host-publishing.png — remote schedule and publication log

On the **remote host (`ak12isst@ak12isst`)**:

```bash
cd ~/test/MatissLiepnieks
date -u
crontab -l
systemctl is-active cron
tail -n 8 publisher.log
```

Show the `*/2 * * * *` job, `active`, and at least three successful scheduled `Published:` messages. Keep UTC timestamps, temperatures, `ak12isst-simulated` and `simulated: true` readable.

### 03-mqtt-received.png — messages received through the broker

On the **receiver**:

```bash
cd ~/ISST
sudo bash scripts/evidence.sh mqtt
```

Wait for at least three scheduled messages. Allow up to six minutes. Show the topic `classroom/cpu/temperature` and the full JSON messages. Their timestamps should be about two minutes apart.

Take the screenshot, then press Ctrl+C. This stops the viewer only. A matching timestamp/source/value must be visible in the host log and database evidence.

### 04-mysql-rows.png — records stored in MySQL

On the **receiver**:

```bash
sudo bash scripts/evidence.sh rows
```

Show actual database rows with ID, source, UTC timestamp and temperature. Verify that at least one row matches a message in `03-mqtt-received.png`. This query excludes the local `test-local-...` smoke-test source.

### 05-two-minute-intervals.png — collection interval

On the **receiver**:

```bash
sudo bash scripts/evidence.sh intervals
```

Show at least three consecutive scheduled rows from the same source, with at least two `interval_seconds` values near 120. Values such as 119, 120 or 121 seconds are consistent with scheduling jitter and integer-second calculation.

The query calculates intervals from the stored timestamps using `LAG()` and `TIMESTAMPDIFF()`. It does not create or alter records. `NULL` identifies the first record for a source. The first setup-to-cron interval may be shorter; use subsequent scheduled rows to demonstrate the two-minute schedule. Do not delete the initial record.

## 3. Capture recommended VM evidence

These images support the 15% VM setup criterion.

### 06-vm-settings.png

Open the receiver VM's details/settings in the actual hypervisor. Capture its name, operating system, allocated RAM, CPU count, disk and network adapter. If one image cannot show them legibly, use `06a-vm-resources.png` and `06b-vm-network-settings.png` instead. Do not change working settings for the screenshot.

### 07-vm-network.png

On the **receiver**:

```bash
hostnamectl
ip -br address
```

Capture the actual Linux distribution and classroom network address. Do not confuse the Docker bridge address with the receiver's classroom interface.

## 4. Save the screenshots on Windows

This submission uses terminal SQL evidence. MySQL Workbench capture is omitted.

The repository workspace already contains this folder:

```text
C:\Users\ML\Downloads\ISST\evidence
```

For each screenshot:

1. Make the required terminal or VM settings window visible.
2. Press **Win+Shift+S** and select the required area.
3. Open the capture notification.
4. Save as PNG in the folder above, using the specified filename.
5. Open the saved file. Check readability and confirm that no password is visible.

Expected directory contents:

```text
evidence/
  README.md
  01-docker-services.png
  02-host-publishing.png
  03-mqtt-received.png
  04-mysql-rows.png
  05-two-minute-intervals.png
  06-vm-settings.png                 # recommended; may use 06a/06b instead
  07-vm-network.png                 # recommended
```

Do not save screenshots only inside either Linux VM. Save them in the Windows repository workspace so they can be reviewed and included in the GitHub submission.

## 5. Review before GitHub publication

- Required images 01–05 exist and open correctly.
- All three receiver services are visible.
- Host publications and receiver messages match.
- MySQL shows matching records.
- At least two consecutive scheduled intervals are approximately 120 seconds.
- Simulation labels are visible and accurately described.
- No screenshot contains credentials.
- VM evidence is included where available.

Update `evidence/README.md` to record the actual capture date and link the images only after capture. Do not mark an item verified before reviewing its image.

GitHub publication follows this review. Repository visibility and the GitHub owner must be specified before creating the remote repository.
