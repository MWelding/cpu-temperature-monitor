SELECT id, source, timestamp AS timestamp_utc, cpu_temperature AS temperature_c
FROM measurements
WHERE LEFT(source, 10) <> 'test-local'
ORDER BY timestamp DESC
LIMIT 8;
