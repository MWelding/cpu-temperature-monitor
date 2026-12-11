"""Run inside the subscriber container to verify the real MQTT -> MySQL path."""
import json
import os
import sys
import time
import uuid
from datetime import datetime, timezone

import paho.mqtt.client as mqtt
import paho.mqtt.publish as publish
from subscriber import connect_db


def smoke():
    source = 'test-local-' + uuid.uuid4().hex[:12]
    payload = {'timestamp': datetime.now(timezone.utc).isoformat(),
               'cpu_temperature': 45.5, 'source': source}
    # Wait until this persistent subscriber has registered its first subscription.
    # During normal startup this is immediate; an explicit timeout fails clearly.
    for attempt in range(10):
        publish.single(os.environ['MQTT_TOPIC'], json.dumps(payload), qos=1,
                       hostname=os.environ['MQTT_HOST'],
                       auth={'username': os.environ['MQTT_USER'], 'password': os.environ['MQTT_PASSWORD']})
        for _ in range(3):
            db = connect_db()
            try:
                cursor = db.cursor()
                cursor.execute('SELECT cpu_temperature FROM measurements WHERE source=%s', (source,))
                rows = cursor.fetchall()
                cursor.close()
            finally:
                db.close()
            if len(rows) == 1 and float(rows[0][0]) == 45.5:
                print(f'PASS: authenticated MQTT publication stored in MySQL ({source}); synthetic test value 45.5 C.')
                return
            time.sleep(1)
    raise RuntimeError('FAIL: synthetic MQTT message was not stored within 30 seconds; inspect subscriber logs')


def show_rows():
    db = connect_db()
    try:
        cursor = db.cursor()
        cursor.execute('SELECT source, timestamp, cpu_temperature FROM measurements ORDER BY timestamp DESC LIMIT 10')
        print('source | timestamp (UTC) | temperature (C)')
        for row in cursor:
            print(' | '.join(map(str, row)))
        print('\nMeasurement intervals (expected approximately 120 seconds; simulated sources end in -simulated):')
        cursor.execute("SELECT source, timestamp, cpu_temperature, TIMESTAMPDIFF(SECOND, "
                       "LAG(timestamp) OVER (PARTITION BY source ORDER BY timestamp), timestamp) "
                       "FROM measurements WHERE LEFT(source,10) <> 'test-local' "
                       "ORDER BY timestamp DESC LIMIT 20")
        for row in cursor:
            print(' | '.join(map(str, row)))
        cursor.close()
    finally:
        db.close()


def watch():
    def connected(client, userdata, flags, reason, properties):
        if reason.is_failure:
            raise RuntimeError(f'MQTT connection rejected: {reason}')
        client.subscribe(os.environ['MQTT_TOPIC'], qos=1)
        print('Listening for incoming measurements; Ctrl+C to stop.', flush=True)

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.username_pw_set(os.environ['MQTT_USER'], os.environ['MQTT_PASSWORD'])
    client.on_connect = connected
    client.on_message = lambda c, u, m: print(m.topic, m.payload.decode(errors='replace'), flush=True)
    client.connect(os.environ['MQTT_HOST'], 1883, 60)
    try:
        client.loop_forever()
    finally:
        client.disconnect()


if __name__ == '__main__':
    {'smoke': smoke, 'rows': show_rows, 'watch': watch}[sys.argv[1]]()
