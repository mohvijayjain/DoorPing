# The only file that talks to Dellivery's TMS.
# tms_key says whose account to use. key is the Idempotency-Key of one change.

import os
import time
import uuid

import requests
from dotenv import load_dotenv

from rate_limit import wait_for_turn

load_dotenv()

TMS_URL = os.getenv("TMS_URL")
MAX_TRIES = 5


def call_tms(tms_key, method, path, data=None, key=None):
    """Send one request to the TMS. Try again if the TMS has a problem."""
    url = TMS_URL + path
    headers = {"Authorization": f"Bearer {tms_key}"}

    # Pincodes are personal, so we don't print them
    name = "pincode check" if "/pincodes/" in path else path

    # The same key goes with every try, so the TMS saves the change only once
    if key:
        headers["Idempotency-Key"] = key

    for attempt in range(1, MAX_TRIES + 1):
        wait = 2 ** (attempt - 1)  # 1, 2, 4, 8 seconds

        # Every try counts towards the 30 calls a minute
        wait_for_turn(tms_key)

        try:
            response = requests.request(
                method, url, json=data, headers=headers, timeout=10
            )

            if response.status_code == 429:
                # Too many calls: the TMS tells us how long to wait
                problem = "too many calls"
                wait = int(response.headers.get("Retry-After", wait))
            elif response.status_code >= 500:
                problem = f"TMS error {response.status_code}"
            else:
                # Either it worked, or our request was wrong (like 404).
                # Trying again would not change the answer.
                response.raise_for_status()
                if attempt > 1:
                    print(f"Try {attempt} of {MAX_TRIES} worked ({name})")
                return response.json()

        except (requests.ConnectionError, requests.Timeout):
            problem = "no reply"

        print(f"Try {attempt} of {MAX_TRIES} failed: {problem} ({name})")

        if attempt < MAX_TRIES:
            time.sleep(wait)

    raise RuntimeError(f"TMS failed {MAX_TRIES} times: {name}")


def get_shipment(tms_key, awb):
    """Read one shipment from the TMS. awb is the tracking number."""
    return call_tms(tms_key, "GET", f"/v1/shipments/{awb}")


def get_failed_page(tms_key, page):
    """Read one page of open failed deliveries, up to 50 of them."""
    return call_tms(tms_key, "GET", f"/v1/ndr?status=open&page={page}&per_page=50")


def get_failed_delivery(tms_key, awb):
    """Read the open failed delivery of one parcel, or None if there isn't one."""
    deliveries = call_tms(tms_key, "GET", f"/v1/ndr?awb={awb}")["data"]
    return deliveries[0] if deliveries else None


def make_key():
    """Make a new key. Use one for each new decision by the customer."""
    return str(uuid.uuid4())


def send_change(tms_key, awb, action, data, key):
    """Send a change to the TMS, then read the shipment back.

    The reply can get lost even when the change was saved,
    so the shipment we read back is the only real proof.
    """
    try:
        call_tms(tms_key, "POST", f"/v1/shipments/{awb}/{action}", data=data, key=key)
    except RuntimeError:
        print(f"No clear answer for {action}, checking {awb}")

    return get_shipment(tms_key, awb)


# Each function below does the same three things:
#   1. Already done? Then don't send it again
#   2. Send the change
#   3. Return True only if the TMS really has it


def book_delivery(tms_key, awb, date, slot, key):
    """Book a new delivery attempt."""
    wanted = {"date": date, "slot": slot}
    if get_shipment(tms_key, awb)["next_attempt"] == wanted:
        return True

    shipment = send_change(tms_key, awb, "reattempt", wanted, key)
    return shipment["next_attempt"] == wanted


def update_address(tms_key, awb, line1, landmark, city, pincode, key):
    """Correct the address. Check the pincode before calling this."""
    wanted = {"line1": line1, "landmark": landmark, "city": city, "pincode": pincode}
    if get_shipment(tms_key, awb)["address"] == wanted:
        return True

    shipment = send_change(tms_key, awb, "address", wanted, key)
    return shipment["address"] == wanted


def switch_to_prepaid(tms_key, awb, key):
    """Let the customer pay online. The TMS sends them the payment link."""
    if get_shipment(tms_key, awb)["payment_mode"] != "COD":
        return True

    shipment = send_change(tms_key, awb, "payment-mode", {"mode": "prepaid"}, key)
    return shipment["payment_mode"] != "COD"


def return_to_seller(tms_key, awb, reason, key):
    """The customer does not want the parcel, so send it back (RTO)."""
    if get_shipment(tms_key, awb)["status"] == "RTO_CONFIRMED":
        return True

    shipment = send_change(tms_key, awb, "rto", {"reason": reason}, key)
    return shipment["status"] == "RTO_CONFIRMED"


def opt_out(tms_key, awb, key):
    """The customer said STOP. Never message them again."""
    if get_shipment(tms_key, awb)["opted_out"]:
        return True

    shipment = send_change(tms_key, awb, "opt-out", {}, key)
    return shipment["opted_out"]


def can_deliver_to(tms_key, pincode):
    """Check that the pincode has 6 digits and Dellivery delivers there."""
    if len(pincode) != 6 or not pincode.isascii() or not pincode.isdigit():
        return False
    return call_tms(tms_key, "GET", f"/v1/pincodes/{pincode}")["serviceable"]


# Which function sends each kind of change
ACTIONS = {
    "reattempt": book_delivery,
    "address": update_address,
    "payment-mode": switch_to_prepaid,
    "rto": return_to_seller,
    "opt-out": opt_out,
}
