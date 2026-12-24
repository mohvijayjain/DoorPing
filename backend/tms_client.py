# The only file that talks to Dellivery's TMS.

import os

import requests
from dotenv import load_dotenv

load_dotenv()

TMS_URL = os.getenv("TMS_URL")
TMS_KEY = os.getenv("TMS_KEY")


def get_shipment(awb):
    """Read one shipment from the TMS. awb is the tracking number."""
    url = f"{TMS_URL}/v1/shipments/{awb}"
    headers = {"Authorization": f"Bearer {TMS_KEY}"}

    response = requests.get(url, headers=headers, timeout=10)

    # Stop here with an error if the TMS did not send the shipment
    response.raise_for_status()

    return response.json()
