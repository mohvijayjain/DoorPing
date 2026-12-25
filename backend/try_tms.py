# Run this to check that we can reach the TMS:
#   uv run try_tms.py DLVS997B3F37

import os
import sys

from tms_client import get_shipment

awb = sys.argv[1]
shipment = get_shipment(os.getenv("TMS_KEY"), awb)

print("Tracking number:", shipment["awb"])
print("Status:", shipment["status"])
print("Next attempt:", shipment["next_attempt"])
