"""Looks inside a queue WITHOUT removing anything (Management API, requeue mode).

Usage: python peek.py <vhost> <queue>     e.g. python peek.py telemetry audit.stale-telemetry
(vhost without the leading slash: Git Bash rewrites "/telemetry" into a Windows path)
Shows, in delivery order: priority, message_id, correlation_id, x-death reason, body.
"""
import base64
import json
import sys
import urllib.request

vhost, queue = "/" + sys.argv[1].lstrip("/"), sys.argv[2]
url = f"http://localhost:15673/api/queues/{urllib.request.quote(vhost, safe='')}/{queue}/get"
request = urllib.request.Request(url, method="POST", headers={"content-type": "application/json"},
                                 data=json.dumps({"count": 50, "ackmode": "ack_requeue_true", "encoding": "auto"}).encode())
request.add_header("Authorization", "Basic " + base64.b64encode(b"admin:admin").decode())
messages = json.load(urllib.request.urlopen(request))
print(f"[peek] {vhost} {queue}: {len(messages)} message(s)")
for m in messages:
    p = m["properties"]
    death = (p.get("headers") or {}).get("x-death") or []
    reason = f" x-death={death[0]['reason']} from {death[0]['queue']}" if death else ""
    print(f"  prio={p.get('priority')} id={str(p.get('message_id'))[:8]} case={p.get('correlation_id')}{reason} | {m['payload'][:110]}")
