-- Run in MySQL Workbench against the receiver's monitoring database.
-- Read-only. Sources ending in -simulated contain generated values.
USE monitoring;

SELECT id, source, timestamp AS timestamp_utc,
       cpu_temperature AS temperature_c,
       TIMESTAMPDIFF(
           SECOND,
           LAG(timestamp) OVER (PARTITION BY source ORDER BY timestamp),
           timestamp
       ) AS interval_seconds
FROM measurements
WHERE LEFT(source, 10) <> 'test-local'
ORDER BY timestamp DESC
LIMIT 12;
