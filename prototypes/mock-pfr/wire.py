"""Shared by the mock and the client: loopback guard and exact decimal JSON."""
import ipaddress
import json
from decimal import Decimal
from json.encoder import encode_basestring


class NotLoopback(ValueError):
    pass


def require_loopback(host):
    """Accept only a literal loopback address. Names are refused, because they need a resolver."""
    try:
        ok = ipaddress.ip_address(host).is_loopback
    except ValueError:
        ok = False
    if not ok:
        raise NotLoopback(f"refused: {host!r} is not a literal loopback address")
    return host


def dumps(value):
    """JSON in which a Decimal keeps its digits and never becomes a binary float."""
    if isinstance(value, str):
        return encode_basestring(value)
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, float):
        raise TypeError("binary floating point is not allowed")
    if isinstance(value, dict):
        return "{" + ",".join(encode_basestring(k) + ":" + dumps(v) for k, v in value.items()) + "}"
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(dumps(v) for v in value) + "]"
    return json.dumps(value, ensure_ascii=False)


def loads(raw):
    return json.loads(raw, parse_float=Decimal)
