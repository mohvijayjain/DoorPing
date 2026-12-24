# The only file that talks to Dellivery's TMS.

import os
import time

import requests
from dotenv import load_dotenv

from rate_limit import wait_for_turn

load_dotenv()

TMS_URL = os.getenv("TMS_URL")
TMS_KEY = os.getenv("TMS_KEY")
MAX_TRIES = 5


def call_tms(method, path):
    """Send one request to the TMS. Try again if the TMS has a problem."""
    url = TMS_URL + path
    headers = {"Authorization": f"Bearer {TMS_KEY}"}

    for attempt in range(1, MAX_TRIES + 1):
        wait = 2 ** (attempt - 1)  # 1, 2, 4, 8 seconds

        # Every try counts towards the 30 calls a minute
        wait_for_turn(TMS_KEY)

        try:
            response = requests.request(method, url, headers=headers, timeout=10)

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
                return response.json()

        except (requests.ConnectionError, requests.Timeout):
            problem = "no reply"

        print(f"Try {attempt} of {MAX_TRIES} failed: {problem} ({path})")

        if attempt < MAX_TRIES:
            time.sleep(wait)

    raise RuntimeError(f"TMS failed {MAX_TRIES} times: {path}")


def get_shipment(awb):
    """Read one shipment from the TMS. awb is the tracking number."""
    return call_tms("GET", f"/v1/shipments/{awb}")
