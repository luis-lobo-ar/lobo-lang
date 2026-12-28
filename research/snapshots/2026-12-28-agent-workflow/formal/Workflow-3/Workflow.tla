------------------------- MODULE Workflow -------------------------
EXTENDS Naturals, TLC
CONSTANT Mode
VARIABLES matches, vacant, valid, phase, writesOriginal, preservesIds, checked, receipt, overwrite
vars == <<matches,vacant,valid,phase,writesOriginal,preservesIds,checked,receipt,overwrite>>
Init == /\ matches \in BOOLEAN /\ vacant \in BOOLEAN /\ valid \in BOOLEAN
        /\ phase = "capture" /\ writesOriginal = FALSE /\ preservesIds = TRUE
        /\ checked = FALSE /\ receipt = FALSE /\ overwrite = FALSE
Capture == /\ phase = "capture"
           /\ phase' = IF matches /\ (vacant \/ Mode = 4) /\ Mode # 5 THEN "reserved" ELSE "rejected"
           /\ overwrite' = (Mode = 4 /\ ~vacant /\ matches)
           /\ UNCHANGED <<matches,vacant,valid,writesOriginal,preservesIds,checked,receipt>>
Edit == /\ phase = "reserved" /\ phase' = "edited"
        /\ writesOriginal' = (Mode = 1)
        /\ UNCHANGED <<matches,vacant,valid,preservesIds,checked,receipt,overwrite>>
Sync == /\ phase = "edited" /\ phase' = "synced" /\ preservesIds' = (Mode # 2)
        /\ UNCHANGED <<matches,vacant,valid,writesOriginal,checked,receipt,overwrite>>
Check == /\ phase = "synced" /\ phase' = "finished"
         /\ checked' = (Mode = 3 \/ (valid /\ preservesIds)) /\ receipt' = TRUE
         /\ UNCHANGED <<matches,vacant,valid,writesOriginal,preservesIds,overwrite>>
Next == Capture \/ Edit \/ Sync \/ Check
Spec == Init /\ [][Next]_vars /\ WF_vars(Next)
Original == ~writesOriginal
Identity == phase = "finished" => preservesIds
Checked == checked => valid /\ preservesIds /\ receipt
Output == ~overwrite
Base == receipt => matches
Positive == matches /\ vacant => <> (phase = "finished" /\ receipt)
Termination == <> (phase \in {"finished","rejected"})
=============================================================================
