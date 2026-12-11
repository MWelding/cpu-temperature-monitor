# CPU Temperature Collection — MQTT and MySQL

Collect one remote temperature value every two minutes. Transfer it by MQTT and store it in MySQL. Docker Compose operates the receiver services.

**Current operating mode: simulation.** The classroom VM exposes no CPU temperature sensors. The publisher generates random values from **45 to 99 °C**, rounded to two decimal places. Messages contain `"simulated": true`; stored sources end in `-simulated`. These values are not physical CPU measurements. Sensor mode remains available for a host with accessible CPU sensors.

## 1. System overview

```text
Remote classroom host                         Receiver VM
~/test/MatissLiepnieks                         ~/ISST

Cron: every 2 minutes
        |
Python publisher -- MQTT / TCP 1883 --> Mosquitto container
  simulation or CPU sensor                         |
                                           Python subscriber container
                                                   |
                                           MySQL 8.4 container
                                                   |
                                           Persistent Docker volume
```

The publisher runs on the remote host. The three receiver services run in Docker Compose. Compose supplies service-name resolution: `mosquitto` and `mysql`. MySQL port 3306 is not published to the classroom network.

| Parameter | Value |
|---|---|
| Receiver used in this installation | `10.152.33.191` |
| Receiver project directory | `~/ISST` |
| Remote login used in this installation | `ak12isst` |
| Remote installation directory | `~/test/MatissLiepnieks` |
| Broker listener | TCP `1883`, username/password authentication |
| MQTT topic | `classroom/cpu/temperature` |
| MQTT QoS / retained flag | `1` / `false` |
| Schedule | `*/2 * * * *` — every even minute |
| Database / application user | `monitoring` / `monitor` |
| Measurement time | UTC |

Replace `10.152.33.191` with the receiver's actual classroom IPv4 address when reproducing this installation. The `172.17.0.1` address shown on this receiver belongs to Docker; it is not the remote MQTT destination.

## 2. Repository contents

| Path | Function |
|---|---|
| `docker-compose.yml` | Receiver services, network, volumes and MySQL health check |
| `mosquitto/mosquitto.conf` | Authenticated listener and broker persistence |
| `mysql/init.sql` | Measurement table initialization |
| `mysql/verification/` | Read-only evidence queries |
| `subscriber/subscriber.py` | MQTT subscription, database writes and acknowledgments |
| `subscriber/measurement.py` | Payload validation and UTC conversion |
| `subscriber/check.py` | Live MQTT viewer and end-to-end smoke test |
| `subscriber/Dockerfile` | Subscriber image |
| `publisher/publisher.py` | Sensor acquisition or simulated value generation; MQTT publication |
| `publisher/configure.py` | Host configuration prompts |
| `publisher/install-cron.sh` | Two-minute cron installation and removal |
| `install-host-publisher.sh` | Self-contained remote-host installer |
| `scripts/install-receiver-deps.sh` | Ubuntu receiver prerequisites |
| `scripts/setup-receiver.py` | Credential generation and broker password hash |
| `scripts/receiver.sh` | Receiver start, stop and checks |
| `scripts/evidence.sh` | Commands for evidence capture |
| `.env.example` | Receiver template; no real passwords |
| `publisher/*example.json` | Sensor and simulation configuration templates |
| `tests/` | Automated software tests |
| `docs/EVIDENCE.md` | Screenshot procedure and acceptance checks |
| `evidence/` | Actual screenshots for submission |

## 3. Prerequisites

| Location | Requirement |
|---|---|
| Receiver | Ubuntu Server 24.04 or 26.04; sudo access; systemd; internet for package/image downloads |
| Receiver software | Docker Engine, Compose v2, Buildx, Python 3 and Git |
| Remote host | Ubuntu/Debian with apt, systemd, Python 3, venv, cron and `flock`; sudo access for installation |
| Network | Remote host can reach the receiver on TCP 1883 |
| File transfer | SSH/SCP, or another classroom-approved method |
| Python packages | Paho MQTT 2.1.0; MySQL Connector in the subscriber; psutil on the publisher |
| Sensor mode only | CPU sensor exposed to psutil on the remote host |

The Dockerfile and host installer install their Python dependencies. No global pip installation is required. Keep clocks synchronized on both machines.

Use port 1883 only on the approved classroom network. This listener does not use TLS. Do not forward it to the public internet. Apply network restrictions at the classroom network or Docker-aware firewall; published Docker ports can bypass ordinary UFW rules.

## 4. Prepare the receiver VM

1. Create a Linux VM in the classroom hypervisor. Suggested resources: 2 vCPUs, 4 GB RAM and a 25 GB disk.
2. Install Ubuntu Server. Create a normal login account with sudo access.
3. Configure a teacher-approved network adapter. A bridged adapter is suitable when the classroom network permits direct VM access.
4. Record the actual VM settings for evidence. Suggested resource values are not proof of the installed configuration.

On the receiver:

```bash
hostnamectl
hostname -I
ip -br address
timedatectl status
```

Obtain this repository and use `~/ISST` as the working directory. Authenticate with GitHub first if the repository is private. For a fork, use its repository URL instead:

```bash
git clone https://github.com/MWelding/cpu-temperature-monitor.git ~/ISST
cd ~/ISST
```

For a pre-publication copy from Windows PowerShell, replace `RECEIVER_USER` and `RECEIVER_IP`:

```powershell
scp -r "C:\Users\ML\Downloads\ISST" RECEIVER_USER@RECEIVER_IP:~/
```

If SSH is unavailable on the receiver, first run `sudo apt install -y openssh-server` and `sudo systemctl enable --now ssh` there. Do not copy the whole folder into an existing installation without checking the destination layout.

## 5. Configure and start Docker services

Run on the receiver from `~/ISST`:

```bash
bash scripts/install-receiver-deps.sh
sudo docker --version
sudo docker compose version
sudo docker run --rm hello-world
sudo python3 scripts/setup-receiver.py --ip 10.152.33.191
```

The setup generates `.env` with random database/MQTT passwords, `mosquitto/passwords` with the MQTT password hash, and `publisher/publisher-config.json` with matching publisher credentials. Plaintext credential files use mode 600. The broker hash file is readable by its container user. These files are excluded from Git.

Run setup once. It refuses to overwrite an existing configuration. To restart an existing installation, use `start` only.

```bash
sudo docker compose config --quiet
sudo bash scripts/receiver.sh start
sudo bash scripts/receiver.sh status
```

Acceptance: Mosquitto running; MySQL running and healthy; subscriber running. The subscriber waits for the MySQL health check and retries broker connections.

Compose mounts `mysql_data` for database storage and `mqtt_data` for broker persistence. Both named volumes survive normal service stops.

## 6. MQTT configuration and test

`mosquitto/mosquitto.conf` enables the listener, disables anonymous access, loads the password file and enables persistence. Compose binds TCP 1883 to `VM_IP` from `.env`.

Run the local end-to-end test:

```bash
sudo bash scripts/receiver.sh test
```

Acceptance: `PASS: authenticated MQTT publication stored in MySQL`. This test inserts 45.5 °C with a unique `test-local-...` source. It verifies broker authentication, subscriber delivery and the database insert. It does not verify remote-host connectivity.

View received messages:

```bash
sudo bash scripts/receiver.sh watch
```

Leave the viewer open until a remote scheduled publication arrives. Press Ctrl+C to stop the viewer. Receiver services continue running.

Example message — illustrative, not screenshot evidence:

```json
{
  "timestamp": "2026-12-11T07:24:01.397508+00:00",
  "cpu_temperature": 49.2,
  "source": "ak12isst-simulated",
  "simulated": true
}
```

The subscriber validates timestamp, source and numeric temperature. It accepts -50 to 150 °C for sensor compatibility; simulation generation uses 45–99 °C. Invalid messages are logged and acknowledged without a database write.

## 7. Database initialization and structure

The MySQL image creates the database and application user from the Compose environment. On first start with an empty data volume, it runs `mysql/init.sql`.

| Column | Type | Purpose |
|---|---|---|
| `id` | `BIGINT UNSIGNED` | Automatic primary key |
| `timestamp` | `DATETIME(6)` | Measurement time, normalized to UTC |
| `cpu_temperature` | `DECIMAL(5,2)` | Temperature in °C |
| `source` | `VARCHAR(100)` | Source identifier; simulation suffix retained |
| `received_at` | `TIMESTAMP(6)` | Database receipt time |

`(source, timestamp)` is unique. Duplicate delivery does not create another row or replace the original value. The subscriber uses parameterized SQL and commits before acknowledging a valid QoS 1 message. The extra JSON field `simulated` is not a separate database column; the source suffix identifies simulated rows.

Inspect the schema and records without displaying database credentials:

```bash
sudo bash scripts/evidence.sh schema
sudo bash scripts/evidence.sh rows
sudo bash scripts/evidence.sh intervals
```

Initialization SQL does not rerun against an existing volume. Editing `.env` does not update passwords already stored in MySQL. Use a migration or database administration command for later changes. Do not delete the data volume to apply a schema change.

## 8. Configure the remote classroom host

The destination is **`~/test/MatissLiepnieks`**, under the remote user's home directory. For the recorded login, this resolves to `/home/ak12isst/test/MatissLiepnieks`.

From the receiver project directory, transfer the installer. Replace `HOST_IP` with the remote host's address:

```bash
scp install-host-publisher.sh ak12isst@HOST_IP:~/
```

Alternatively, transfer the same file from Windows PowerShell:

```powershell
scp "C:\Users\ML\Downloads\ISST\install-host-publisher.sh" ak12isst@HOST_IP:~/
```

On the receiver, obtain the MQTT password privately:

```bash
cd ~/ISST
sudo grep '^MQTT_PASSWORD=' .env
```

Use only the value after `=` at the host password prompt. Do not include this output in screenshots or Git.

On the remote host, run as the normal login user, **without sudo**:

```bash
bash ~/install-host-publisher.sh 10.152.33.191 --simulate
```

The installer creates/checks the destination, installs dependencies and source files, creates `.venv`, and configures simulation mode. Accept the receiver address and `classroom` username defaults; enter the MQTT password. It adds `-simulated` to the source name and saves a mode-600 configuration file.

It generates one local sample and one MQTT test publication. Only after a successful publication does it install the two-minute cron entry. On a rerun, an existing cron entry remains until explicitly removed.

Check on the remote host:

```bash
cd ~/test/MatissLiepnieks
.venv/bin/python publisher.py --read-only
crontab -l
systemctl is-active cron
tail -n 10 publisher.log
```

The schedule starts with `*/2 * * * *`. `flock` prevents overlapping runs. Cron uses absolute paths. Logs are written to `~/test/MatissLiepnieks/publisher.log`.

For physical sensor mode, run the installer without `--simulate` and select an actual CPU sensor. If none are available, sensor-mode setup stops.

## 9. Start and stop the complete system

### Start

On the receiver:

```bash
cd ~/ISST
sudo bash scripts/receiver.sh start
```

On an already configured remote host, restore this project's schedule if it was removed:

```bash
cd ~/test/MatissLiepnieks
bash install-cron.sh
```

This command also makes one immediate publication. For a new host, use section 8 instead.

### Stop

First remove this project's schedule on the remote host:

```bash
cd ~/test/MatissLiepnieks
bash install-cron.sh --remove
```

Then stop receiver services:

```bash
cd ~/ISST
sudo bash scripts/receiver.sh stop
```

Other cron jobs and Docker named volumes are preserved. Do not add `-v` to `docker compose down` unless you intend to delete the collected data. Receiver containers use `restart: unless-stopped`; a manually stopped receiver must be started again.

## 10. Verification and screenshots

Follow **[docs/EVIDENCE.md](docs/EVIDENCE.md)**. Actual screenshots and their review status are in **[evidence/](evidence/README.md)**. Container state, host publication, stored rows and 119–120 second intervals have been verified in the supplied images. The MQTT reception screenshot requires replacement; the VM network capture is partial. Evidence is not yet complete.

The submission uses terminal SQL evidence. MySQL Workbench evidence was omitted at the author's request.

Acceptance checks:

1. All three receiver containers run; MySQL is healthy.
2. The remote host publishes scheduled MQTT messages.
3. A receiver topic subscription displays the same messages.
4. MySQL contains matching source, UTC timestamp and temperature values.
5. At least three consecutive scheduled readings demonstrate two intervals of approximately 120 seconds.

Allow at least six minutes after installation. Initial setup/manual publications may create a shorter first interval. During capture, do not publish manually. Retain the original records; do not edit the database to improve evidence.

Publication success confirms the broker acknowledgment. MySQL output independently confirms storage. The reception and database screenshots should contain at least one matching timestamp/source/value.

| Assessment item | Weight | Implementation / evidence |
|---|---:|---|
| Receiver VM | 15% | Section 4; VM settings and network screenshots |
| Remote classroom host | 15% | Section 8; cron and publisher log |
| MQTT broker | 10% | Mosquitto config; authenticated test; received messages |
| MySQL database | 10% | Initialization SQL, schema and stored rows |
| Data collection and storage | 20% | Publisher, validator and subscriber source; simulation identified |
| Docker Compose | 10% | Three receiver services; service-state screenshot |
| Verification | 10% | Actual screenshots and two-minute interval query |
| GitHub repository | 10% | Source, templates, reproducible README and evidence |

Simulation is a change from the original physical-temperature requirement. This repository records that change; it does not assert instructor acceptance or a grading result.

## 11. Troubleshooting

| Condition | Check / corrective action |
|---|---|
| Installer rejects Ubuntu version | Use the current dependency installer; it checks package availability instead of requiring 24.04. |
| Package has no candidate | Run `sudo apt update`; check required Ubuntu repositories, including universe. |
| Docker permission denied | Use the documented `sudo` receiver commands. |
| Password hash setup fails | Use the current setup script; it separates the hash from Mosquitto warnings. |
| Receiver configuration already exists | Do not regenerate it. Start existing services or inspect the configuration. |
| No sensors on remote VM | Use `--simulate` for this installation, or supply an accessible CPU sensor for sensor mode. |
| Password prompt repeats | Enter the receiver's MQTT password. Blank input works only when a valid password is already saved. |
| MQTT refused or timed out | Check receiver IP, broker status and TCP 1883 connectivity. Ping alone is insufficient. |
| MQTT authentication rejected | Check MQTT username/password; the Linux login password is different. |
| No scheduled rows | Read remote `publisher.log`, `crontab -l` and `systemctl status cron --no-pager`; then inspect subscriber logs. |
| First interval is below 120 seconds | Setup/manual publication preceded cron. Inspect subsequent scheduled intervals. |
| Publication logged but no row | Refresh the query; inspect subscriber and MySQL logs. |
| Database authentication fails after `.env` edit | Existing MySQL passwords do not change automatically. Restore matching settings or update MySQL credentials. |
| Old display says “Real measurement intervals” | Use `scripts/evidence.sh intervals`, or rebuild with the current subscriber. The source suffix still identifies simulation. |
| Host folder is not writable | Have the owner grant the login user access. Run the host installer as that normal user. |

Receiver diagnostic commands:

```bash
cd ~/ISST
sudo docker compose ps
sudo docker compose logs --tail 100 subscriber mysql mosquitto
```

Cron does not replay missed readings. The publisher has no durable offline queue. Broker persistence and the persistent subscriber session improve recovery, but do not guarantee loss-free operation during outages. Host publisher logs are not automatically rotated.

## 12. Software checks and installer maintenance

```bash
python3 -m unittest discover -s tests -v
python3 -m compileall -q scripts subscriber publisher tests
for script in scripts/*.sh publisher/*.sh install-host-publisher.sh; do
  bash -n "$script" || exit 1
done
```

Tests cover validation, UTC conversion, simulation, sensor-free setup, database acknowledgment behavior, and hash parsing. They do not replace live MQTT/MySQL and screenshot checks.

After changing publisher source files, regenerate the transferable installer:

```bash
python3 scripts/build-host-installer.py
```

## 13. Repository submission

Complete the evidence procedure before GitHub publication. Include source, templates, documentation and actual evidence images. Exclude `.env`, broker password hashes, actual publisher configuration, `.venv`, logs and Python caches. `.gitignore` defines these exclusions.

Review screenshots for displayed passwords. Keep commands, host identity and timestamps readable. Do not submit a screenshot of `.env` or the password-retrieval command.

## References

- [Docker Compose startup order](https://docs.docker.com/compose/how-tos/startup-order/)
- [Paho MQTT client API](https://eclipse.dev/paho/files/paho.mqtt.python/html/client.html)
- [Mosquitto password utility](https://mosquitto.org/man/mosquitto_passwd-1.html)
- [psutil documentation](https://psutil.io/)
