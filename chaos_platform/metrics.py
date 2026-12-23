from prometheus_client import Counter, Gauge, Histogram

ACTIVE_EXPERIMENTS = Gauge("chaos_active_experiments", "Currently active experiments")
ACTIVE_FAULTS = Gauge("chaos_active_faults", "Currently active faults", ["fault_type"])
ABORTS = Counter("chaos_aborts_total", "Automatic and manual aborts", ["reason"])
CLEANUP_SECONDS = Histogram("chaos_cleanup_seconds", "Fault cleanup duration")
BLAST_RADIUS = Gauge("chaos_blast_radius_user_percent", "Measured affected user percentage")
HEARTBEAT_AGE = Gauge("chaos_controller_heartbeat_age_seconds", "Controller heartbeat age")

