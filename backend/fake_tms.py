# A pretend TMS for our tests. It runs in memory, so no internet is needed.
# Put names in "problems" to make it misbehave, for example ["500", "lost reply"].

import json

import requests

deliveries = []   # failed deliveries, one on each page
shipments = {}    # tracking number -> shipment
used_keys = set()  # Idempotency-Keys the TMS has already seen
problems = []     # what should go wrong next, in order
calls = []        # every call we received
keys_seen = []    # the TMS key sent with each call


def reset():
    """Start each test with a clean TMS and one failed delivery."""
    shipments.clear()
    used_keys.clear()
    problems.clear()
    calls.clear()
    keys_seen.clear()
    deliveries[:] = [make_delivery("AWB1"), make_delivery("AWB2"), make_delivery("AWB3")]
    for delivery in deliveries:
        shipments[delivery["awb"]] = make_shipment(delivery["awb"])


def make_shipment(awb):
    return {
        "awb": awb,
        "status": "NDR",
        "next_attempt": None,
        "address": {"line1": "Old address", "city": "Pune", "pincode": "411001"},
        "payment_mode": "COD",
        "opted_out": False,
        "changes": [],  # every change the TMS really saved
    }


def make_delivery(awb, ndr_id=None, day=20, phone=None):
    """One failed delivery, in the same shape as the real TMS sends it."""
    return {
        "ndr_id": ndr_id or f"NDR-{awb}",
        "awb": awb,
        "brand": "Demo Brand",
        "reason_code": "COD_NOT_READY",
        "courier_remark": "Customer had no cash",
        "attempt_no": 1,
        "attempted_at": f"2026-12-{day}T10:00:00Z",
        "payment_mode": "COD",
        "cod_amount": 500,
        "customer": {"name": "Asha", "phone": phone or f"phone-{awb}", "preferred_language": None},
        "address": {"line1": "Flat 302", "city": "Pune", "pincode": "411001"},
        "items": [],
    }


def make_response(status, data, headers=None):
    """Build a reply that looks like a real one from the TMS."""
    response = requests.Response()
    response.status_code = status
    response._content = json.dumps(data).encode()
    response.headers.update(headers or {})
    return response


def fake_request(method, url, json=None, headers=None, timeout=None):
    """Takes the place of requests.request in our tests."""
    calls.append(f"{method} {url}")
    keys_seen.append(headers["Authorization"])
    problem = problems.pop(0) if problems else None

    # These problems happen before the TMS does any work
    if problem == "500":
        return make_response(500, {})
    if problem == "too many calls":
        return make_response(429, {}, {"Retry-After": "7"})

    response = do_the_work(method, url, json, headers)

    # The dangerous one: the work is done, but we never hear back
    if problem == "lost reply":
        raise requests.Timeout()

    return response


def do_the_work(method, url, data, headers):
    if "/v1/ndr?awb=" in url:
        awb = url.split("awb=")[1]
        return make_response(200, {"data": [d for d in deliveries if d["awb"] == awb]})

    if "/v1/ndr" in url:
        page = int(url.split("page=")[1].split("&")[0])
        next_page = page + 1 if page < len(deliveries) else None
        return make_response(200, {"data": [deliveries[page - 1]], "next_page": next_page})

    if "/v1/pincodes/" in url:
        return make_response(200, {"serviceable": not url.endswith("999999")})

    awb = url.split("/shipments/")[1].split("/")[0]
    if awb not in shipments:
        return make_response(404, {})
    shipment = shipments[awb]

    if method == "POST":
        key = headers.get("Idempotency-Key")
        # Like the real TMS: a key it has seen before changes nothing
        if key not in used_keys:
            save_change(shipment, url.split("/")[-1], data)
        if key:
            used_keys.add(key)

    return make_response(200, shipment)


def save_change(shipment, action, data):
    shipment["changes"].append(action)

    if action == "reattempt":
        shipment["status"] = "REATTEMPT_SCHEDULED"
        shipment["next_attempt"] = data
    elif action == "address":
        shipment["address"] = data
    elif action == "payment-mode":
        shipment["payment_mode"] = "PREPAID_PENDING"
    elif action == "rto":
        shipment["status"] = "RTO_CONFIRMED"
    elif action == "opt-out":
        shipment["opted_out"] = True
