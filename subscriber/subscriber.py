"""Acknowledge valid QoS 1 messages only after the database commit."""
import logging
import os
import time

import mysql.connector
import paho.mqtt.client as mqtt
from measurement import parse_measurement

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
LOG = logging.getLogger(__name__)


def connect_db():
    return mysql.connector.connect(
        host=os.environ['DB_HOST'], user=os.environ['DB_USER'],
        password=os.environ['DB_PASSWORD'], database=os.environ['DB_NAME'],
        connection_timeout=10,
    )


def store(measurement):
    db = connect_db()
    try:
        cursor = db.cursor()
        try:
            cursor.execute(
                'INSERT INTO measurements (timestamp, cpu_temperature, source) '
                'VALUES (%s, %s, %s) ON DUPLICATE KEY UPDATE id=id', measurement)
            db.commit()
        finally:
            cursor.close()
    finally:
        db.close()


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code.is_failure:
        LOG.error('MQTT connection rejected: %s', reason_code)
        return
    client.subscribe(os.environ['MQTT_TOPIC'], qos=1)
    LOG.info('Connected; subscribing to %s', os.environ['MQTT_TOPIC'])


def on_subscribe(client, userdata, mid, reason_codes, properties):
    if any(code.is_failure for code in reason_codes):
        LOG.error('MQTT subscription rejected')
    else:
        LOG.info('Subscription ready')


def on_message(client, userdata, message):
    try:
        measurement = parse_measurement(message.payload)
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError) as error:
        LOG.warning('Rejected invalid measurement: %s', error)
        client.ack(message.mid, message.qos)
        return
    # A short retry helps transient failures. If still unavailable, restart so
    # the broker redelivers the unacknowledged message to this persistent client.
    for attempt in range(3):
        try:
            store(measurement)
            break
        except mysql.connector.Error:
            LOG.exception('Database write failed (attempt %s/3)', attempt + 1)
            if attempt == 2:
                raise
            time.sleep(2)
    client.ack(message.mid, message.qos)
    LOG.info('Stored UTC=%s temperature=%s C source=%s', *measurement)


def main():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                         client_id='cpu-monitor-subscriber', clean_session=False,
                         manual_ack=True)
    client.username_pw_set(os.environ['MQTT_USER'], os.environ['MQTT_PASSWORD'])
    client.on_connect = on_connect
    client.on_subscribe = on_subscribe
    client.on_message = on_message
    client.reconnect_delay_set(min_delay=1, max_delay=30)
    client.connect_async(os.environ['MQTT_HOST'], 1883, 60)
    client.loop_forever(retry_first_connection=True)


if __name__ == '__main__':
    main()
