"""Validate the wire format independently of MQTT and MySQL."""
import json
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation


def parse_measurement(payload):
    if len(payload) > 4096:
        raise ValueError("Payload exceeds 4096 bytes")
    data = json.loads(payload)
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object")
    source = data["source"]
    if not isinstance(source, str) or not source.strip() or len(source) > 100:
        raise ValueError("source must contain 1 to 100 characters")
    timestamp = datetime.fromisoformat(data["timestamp"].replace("Z", "+00:00"))
    if timestamp.tzinfo is None:
        raise ValueError("timestamp must include a timezone")
    timestamp = timestamp.astimezone(timezone.utc).replace(tzinfo=None)
    raw = data["cpu_temperature"]
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise ValueError("cpu_temperature must be a JSON number")
    try:
        temperature = Decimal(str(raw))
        if not temperature.is_finite() or not Decimal('-50') <= temperature <= Decimal('150'):
            raise ValueError("Temperature outside -50 to 150 C")
        temperature = temperature.quantize(Decimal('0.01'))
    except InvalidOperation as error:
        raise ValueError("Invalid temperature") from error
    return timestamp, temperature, source
