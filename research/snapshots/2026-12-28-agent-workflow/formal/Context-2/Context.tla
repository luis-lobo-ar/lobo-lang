------------------------- MODULE Context -------------------------
EXTENDS Naturals, TLC
CONSTANT Mode
VARIABLES budget, matches, phase, status, bytes, root, facts
vars == <<budget,matches,phase,status,bytes,root,facts>>
Init == /\ budget \in 1..3 /\ matches \in BOOLEAN /\ phase = "pending"
        /\ status = "pending" /\ bytes = 0 /\ root = FALSE /\ facts = FALSE
Resolve == /\ phase = "pending" /\ phase' = "done"
           /\ LET accepted == matches \/ Mode = 3
                  fits == budget >= 2
              IN /\ status' = IF ~accepted THEN "conflict" ELSE IF Mode = 4 \/ (~fits /\ Mode # 1) THEN "incomplete" ELSE "ok"
                 /\ root' = (accepted /\ Mode # 4 /\ (fits \/ Mode = 1))
                 /\ facts' = (accepted /\ Mode # 4 /\ fits)
                 /\ bytes' = IF accepted /\ Mode # 4 /\ fits THEN (IF Mode = 2 THEN 3 ELSE budget) ELSE 1
           /\ UNCHANGED <<budget,matches>>
Next == Resolve
Spec == Init /\ [][Next]_vars /\ WF_vars(Next)
Facts == root => facts
Budget == bytes <= budget
Base == status = "ok" => matches
Positive == phase = "done" /\ matches /\ budget >= 2 => status = "ok"
Termination == <> (phase = "done")
=============================================================================
