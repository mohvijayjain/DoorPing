# The TMS allows 30 calls a minute for each key.
# We stop at 28, to stay safely under the limit.

import threading
import time

MAX_CALLS = 28
ONE_MINUTE = 60

# For each key, the times of its recent calls
call_times = {}

# Lets only one call check the list at a time
lock = threading.Lock()


def wait_for_turn(key):
    """Wait until this key is allowed to make another call."""
    while True:
        with lock:
            now = time.monotonic()  # a steady clock, in seconds

            # Keep only the calls made in the last minute
            recent = [t for t in call_times.get(key, []) if now - t < ONE_MINUTE]
            call_times[key] = recent

            if len(recent) < MAX_CALLS:
                recent.append(now)
                return

            # Full: wait until the oldest call is just over a minute old
            wait = ONE_MINUTE - (now - recent[0]) + 0.1

        print(f"Close to the TMS limit, waiting {wait:.0f} seconds")
        time.sleep(wait)
