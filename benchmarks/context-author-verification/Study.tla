---- MODULE Study ----
EXTENDS Naturals, TLC
CONSTANT Mode
VARIABLES done, commands, requests, complete, correct, preserved, tools, comprehension, op, accepted, permitted
vars == <<done,commands,requests,complete,correct,preserved,tools,comprehension,op,accepted,permitted>>
Expected == complete /\ correct /\ preserved /\ commands<=16 /\ requests<=6
Access == IF comprehension THEN (op="check" \/ (tools /\ op="context"))
          ELSE (op \in {"check","sync"} \/ (tools /\ op \in {"context","author"}))
Init == /\ done=FALSE /\ commands \in {16,17} /\ requests \in {6,7}
        /\ complete \in BOOLEAN /\ correct \in BOOLEAN /\ preserved \in BOOLEAN
        /\ tools \in BOOLEAN /\ comprehension \in BOOLEAN /\ op \in {"check","sync","context","author"}
        /\ accepted=FALSE /\ permitted=FALSE
Evaluate == /\ ~done /\ done'=TRUE
            /\ accepted'=(IF Mode=1 THEN complete /\ correct /\ preserved /\ commands<=16 ELSE Expected)
            /\ permitted'=(IF Mode=2 THEN TRUE ELSE Access)
            /\ UNCHANGED <<commands,requests,complete,correct,preserved,tools,comprehension,op>>
Spec == Init /\ [][Evaluate]_vars /\ WF_vars(Evaluate)
Decision == done => (accepted=Expected)
Permission == done => (permitted=Access)
Termination == <>done
====
