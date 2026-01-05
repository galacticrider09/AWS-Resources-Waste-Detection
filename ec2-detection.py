import boto3
from datetime import datetime, timezone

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

    for reservation in resp["Reservations"]:
        for instance in reservation["Instances"]:
            instance_id = instance["InstanceId"]
            state = instance["State"]["Name"]
            name = get_instance_name(instance.get("Tags"))
            duration = "N/A"

            # If RUNNING → use LaunchTime
            if state == "running":
                launch_time = instance["LaunchTime"]
                duration = now - launch_time

            # If STOPPED → parse StateTransitionReason
            elif state == "stopped":
                reason = instance.get("StateTransitionReason", "")
                if "(" in reason:
                    ts = reason.split("(")[-1].replace(" GMT)", "")
                    stopped_time = datetime.strptime(
                        ts, "%Y-%m-%d %H:%M:%S"
                    ).replace(tzinfo=timezone.utc)
                    duration = now - stopped_time

            print(
                f"ID: {instance_id} | "
                f"Name: {name} | "
                f"State: {state} | "
                f"Time in state: {duration}"
            )


list_instances()