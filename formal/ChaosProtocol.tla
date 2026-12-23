---- MODULE ChaosProtocol ----
EXTENDS Naturals, TLC

CONSTANT MaxTicks

VARIABLES state, faultActive, alarm, watchdogHealthy, lease, now, blastRadius

vars == <<state, faultActive, alarm, watchdogHealthy, lease, now, blastRadius>>

Init ==
  /\ state = "Pending"
  /\ faultActive = FALSE
  /\ alarm = FALSE
  /\ watchdogHealthy = TRUE
  /\ lease = 2
  /\ now = 0
  /\ blastRadius = 5

Arm ==
  /\ state = "Pending"
  /\ watchdogHealthy
  /\ blastRadius <= 5
  /\ state' = "Armed"
  /\ UNCHANGED <<faultActive, alarm, watchdogHealthy, lease, now, blastRadius>>

Inject ==
  /\ state = "Armed"
  /\ now < lease
  /\ state' = "Running"
  /\ faultActive' = TRUE
  /\ UNCHANGED <<alarm, watchdogHealthy, lease, now, blastRadius>>

RaiseAlarm ==
  /\ state = "Running"
  /\ alarm' = TRUE
  /\ state' = "Aborting"
  /\ UNCHANGED <<faultActive, watchdogHealthy, lease, now, blastRadius>>

ExpireLease ==
  /\ faultActive
  /\ now >= lease
  /\ state' = "Cleaning"
  /\ UNCHANGED <<faultActive, alarm, watchdogHealthy, lease, now, blastRadius>>

Cleanup ==
  /\ state \in {"Aborting", "Cleaning", "Running"}
  /\ (alarm \/ now >= lease)
  /\ state' = "Completed"
  /\ faultActive' = FALSE
  /\ UNCHANGED <<alarm, watchdogHealthy, lease, now, blastRadius>>

Tick ==
  /\ now < MaxTicks
  /\ now' = now + 1
  /\ UNCHANGED <<state, faultActive, alarm, watchdogHealthy, lease, blastRadius>>

Next == Arm \/ Inject \/ RaiseAlarm \/ ExpireLease \/ Cleanup \/ Tick
Spec == Init /\ [][Next]_vars

BlastRadiusSafe == blastRadius <= 5
FaultHasDeadline == faultActive => lease <= MaxTicks
CompletedIsClean == state = "Completed" => ~faultActive
AlarmStopsRunning == alarm => state # "Running"
====

