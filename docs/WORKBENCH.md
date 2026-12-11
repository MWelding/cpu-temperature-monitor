# MySQL Workbench evidence

Use Workbench on Windows to display the receiver's existing MySQL records. Do not copy records into another database.

## 1. Find the database container address

MySQL has no published host port. Use Workbench's Standard TCP/IP over SSH method. The SSH connection terminates on the receiver; its MySQL target is the container's internal IPv4 address. This does not require changing Compose or restarting services.

On the receiver, run:

```bash
cd ~/ISST
sudo docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' "$(sudo docker compose ps -q mysql)"
```

Record the address returned, for example `172.18.0.3`. Use the actual result, not the example. If the container is recreated later, repeat this command and update the connection.

Obtain the application database password privately:

```bash
sudo grep '^MYSQL_PASSWORD=' .env
```

Use only the value after `=`. This is the MySQL password, not the MQTT password. Do not photograph or commit this output.

## 2. Create the Windows Workbench connection

Open MySQL Workbench and select the `+` beside MySQL Connections.

| Field | Value |
|---|---|
| Connection name | `CPU Monitor - Receiver` |
| Connection method | `Standard TCP/IP over SSH` |
| SSH Hostname | `10.152.33.191:22` |
| SSH Username | `ml` |
| SSH password | Receiver Linux login password; enter privately when prompted |
| MySQL Hostname | Actual container IPv4 address from section 1 |
| MySQL Server Port | `3306` |
| Username | `monitor` |
| MySQL password | Value of `MYSQL_PASSWORD` from the receiver |
| Default Schema | `monitoring` |

Select Test Connection. Enter credentials yourself. If an SSH host-key prompt appears, verify that it is your receiver before accepting. Open the saved connection after the test succeeds.

If Workbench uses an existing local MySQL connection, close that SQL editor and open `CPU Monitor - Receiver`. The evidence must show the actual receiver database.

## 3. Display rows and intervals

Open `mysql/verification/workbench.sql` from the Windows project folder using File > Open SQL Script. Run the full script with the SQL execution button. It is read-only apart from selecting the active schema.

The result includes ID, source, UTC measurement time, temperature and interval seconds. Confirm:

- The source ends in `-simulated`.
- Values are from 45 to 99 C for the simulated publisher.
- At least three consecutive scheduled records are visible.
- At least two consecutive interval values are approximately 120 seconds.

Expand `monitoring` and `Tables` in the schema navigator so `measurements` is visible. Enlarge the result grid and timestamp column until values are readable. Keep the connection name, SQL and result grid in the capture.

## 4. Save the evidence

Press Win+Shift+S and capture Workbench. Open the capture notification and save it as:

```text
C:\Users\ML\Downloads\ISST\evidence\08-mysql-workbench.png
```

This supplements the required terminal database and interval evidence. Do not include a connection-password dialog in the screenshot.

Reference: [Workbench Standard TCP/IP over SSH](https://dev.mysql.com/doc/workbench/en/wb-mysql-connections-methods-ssh.html).
