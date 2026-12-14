# Camera Uptime Monitor Lab

Python CLI lab that distinguishes explicitly reported camera failures from missing monitoring data. Uses fictional CSV check-ins and a JSON schedule. It does not connect to cameras or networks.

## Run

Use Python 3.10 or newer. No extra packages are needed.

    python monitor.py
    python -m unittest -v

## What the report means

- **Offline:** An explicit offline status was received at a scheduled time.
- **Missing:** No status arrived for a scheduled check-in. The camera state is unknown.
- **Coverage:** Received check-ins divided by expected check-ins.
- **Online among received:** Online check-ins divided by received check-ins. This value is unavailable when there are no reports. It is not the camera's continuous uptime.

The window is start-inclusive and end-exclusive. Timestamps must carry an offset; the report uses UTC. The lab expects one row per scheduled slot and rejects duplicate or off-schedule observations instead of making silent assumptions about them.

## Analyst takeaway

Hall reports offline at 08:10 and 08:15 and reports online again at 08:20. It has full coverage, but the exact outage start and end are unknown. Storage did not report at 08:10 or 08:15; check the monitoring pipeline or another trusted source before calling it down. Entry never reported, so begin by checking whether monitoring for that camera was configured.
