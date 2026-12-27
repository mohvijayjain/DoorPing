# The numbers for the Reports page, for the last 7 days.
# A rescue means: a new delivery is booked, and we checked it in the TMS.

import os
from datetime import datetime, time, timedelta

import rules
from database import connect

RETURN_COST = [150, 200]  # rupees for one returned parcel, from the client's brief
TARGET_HOURS = 2


def weekly_report():
    today = rules.now_in_india().date()
    dates = [today - timedelta(days=days) for days in range(6, -1, -1)]
    start = datetime.combine(dates[0], time(), rules.INDIA)

    with connect() as db:
        # A parcel that failed again is counted once, with its newest chat
        chats = db.execute(
            """SELECT reason_code, outcome, resolved_at, first_contacted_at, cost_inr,
                      id IN (SELECT conversation_id FROM timeline WHERE kind = 'customer') AS replied,
                      ARRAY(SELECT action FROM tms_writes
                            WHERE conversation_id = conversations.id AND status = 'done') AS changes
               FROM conversations
               WHERE created_at >= %s AND outcome IS DISTINCT FROM 'failed_again'""",
            (start,),
        ).fetchall()

    contacted = [chat for chat in chats if chat["first_contacted_at"]]
    resolved = [chat for chat in chats if chat["resolved_at"]]  # also people who said STOP before we wrote
    rescued = [chat for chat in contacted if chat["outcome"] == "rescued"]

    return {
        "simulated": False,
        "demo": os.getenv("OPS_OPEN") == "true",  # the page then explains the sandbox data
        "period": f"Last 7 days · {dates[0]:%d %b} – {today:%d %b}",
        "failures": len(chats),
        "replied": sum(chat["replied"] for chat in contacted),
        "resolved": len(resolved),
        "medianMinutes": median_minutes([chat for chat in resolved if chat["first_contacted_at"]]),
        "targetHours": TARGET_HOURS,
        "costPerRescue": cost_per_rescue(chats, rescued),
        "returnCost": RETURN_COST,
        "days": [count_day(date, contacted) for date in dates],
        "outcomes": count_outcomes(rescued),
        "reasons": count_reasons(contacted),
    }


def percent(part, whole):
    rate = 100 * part / whole if whole else 0
    return round(rate, 1) if rate < 10 else round(rate)  # so 0.4% is not shown as 0%


def median_minutes(chats):
    """Half of the chats were faster than this, and half were slower."""
    if not chats:
        return None
    minutes = sorted((chat["resolved_at"] - chat["first_contacted_at"]).total_seconds() / 60 for chat in chats)
    return round(minutes[len(minutes) // 2])


def cost_per_rescue(chats, rescued):
    """All LLM costs, also for chats that failed, divided by the rescues."""
    if not rescued:
        return None
    return round(float(sum(chat["cost_inr"] for chat in chats)) / len(rescued), 2)


def count_day(date, contacted):
    that_day = [chat for chat in contacted if chat["first_contacted_at"].astimezone(rules.INDIA).date() == date]
    return {
        "name": f"{date:%A}",
        "contacted": len(that_day),
        "rescued": sum(chat["outcome"] == "rescued" for chat in that_day),
    }


def count_outcomes(rescued):
    """Every rescue has a new date. Some also needed another fix, so count that fix."""
    prepaid = [chat for chat in rescued if "payment-mode" in chat["changes"]]
    address = [chat for chat in rescued if "address" in chat["changes"] and chat not in prepaid]
    return [
        {"name": "New delivery date", "count": len(rescued) - len(prepaid) - len(address)},
        {"name": "Address corrected", "count": len(address)},
        {"name": "Switched to prepaid", "count": len(prepaid)},
    ]


def count_reasons(contacted):
    """The rescue rate for each reason, highest first."""
    rates = []
    for code in {chat["reason_code"] for chat in contacted}:
        chats = [chat for chat in contacted if chat["reason_code"] == code]
        rescued = sum(chat["outcome"] == "rescued" for chat in chats)
        rates.append({"code": code, "rescueRate": percent(rescued, len(chats))})
    return sorted(rates, key=lambda reason: (-reason["rescueRate"], reason["code"]))
