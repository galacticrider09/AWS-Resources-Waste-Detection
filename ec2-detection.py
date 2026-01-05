import boto3
from datetime import datetime, timezone


# ---------------- THRESHOLDS ----------------
STOPPED_THRESHOLD_HOURS = 72   # 3 days
RUNNING_THRESHOLD_HOURS = 3    # 3 hours



ec2 = boto3.client("ec2")

def get_instance_name(tags):
    if not tags:
        return "N/A"
    for tag in tags:
        if tag["Key"] == "Name":
            return tag["Value"]
    return "N/A"



def list_instances():
    resp = ec2.describe_instances()
    now = datetime.now(timezone.utc)
    results = []

    for reservation in resp["Reservations"]:
        for instance in reservation["Instances"]:
            instance_id = instance["InstanceId"]
            state = instance["State"]["Name"]
            name = get_instance_name(instance.get("Tags"))
            duration_hours = None

            if state == "running":
                duration = now - instance["LaunchTime"]
                duration_hours = duration.total_seconds() / 3600

            elif state == "stopped":
                reason = instance.get("StateTransitionReason", "")
                if "(" in reason:
                    ts = reason.split("(")[-1].replace(" GMT)", "")
                    stopped_time = datetime.strptime(
                        ts, "%Y-%m-%d %H:%M:%S"
                    ).replace(tzinfo=timezone.utc)
                    duration = now - stopped_time
                    duration_hours = duration.total_seconds() / 3600

            results.append({
                "instance_id": instance_id,
                "name": name,
                "state": state,
                "hours_in_state": duration_hours
            })

    return results

instances = list_instances()
for i in instances:
    print(i)


def classify_instances(instances):
    waste = []
    suspicious = []

    for i in instances:
        hours = i["hours_in_state"]
        if hours is None:
            continue

        if i["state"] == "stopped" and hours > STOPPED_THRESHOLD_HOURS:
            i["reason"] = "Stopped > 3 days"
            waste.append(i)

        elif i["state"] == "running" and hours > RUNNING_THRESHOLD_HOURS:
            i["reason"] = "Running > 3 hours"
            suspicious.append(i)

    return waste, suspicious


# ---------------- OUTPUT ----------------
def print_report(waste, suspicious):
    if not waste and not suspicious:
        print("✅ No EC2 issues detected.")
        return

    if waste:
        print("\n🚨 WASTE (Action Required)")
        for w in waste:
            print(
                f"- {w['instance_id']} ({w['name']}) | "
                f"{round(w['hours_in_state'], 2)} hours | {w['reason']}"
            )

    if suspicious:
        print("\n⚠️ SUSPICIOUS (Review Recommended)")
        for s in suspicious:
            print(
                f"- {s['instance_id']} ({s['name']}) | "
                f"{round(s['hours_in_state'], 2)} hours | {s['reason']}"
            )


# ---------------- MAIN ----------------
if __name__ == "__main__":
    instances = list_instances()
    waste, suspicious = classify_instances(instances)
    print_report(waste, suspicious)