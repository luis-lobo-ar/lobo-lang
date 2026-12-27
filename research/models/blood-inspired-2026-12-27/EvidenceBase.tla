-------------------------- MODULE EvidenceBase --------------------------
EXTENDS Naturals, TLC
CONSTANT Mode
VARIABLES base, subject, environment, actionful, branch, phase, accepted, receiptBase, published
vars == <<base, subject, environment, actionful, branch, phase, accepted, receiptBase, published>>
Hash(revision, symbol) == IF symbol = "A" THEN revision ELSE 0
Eligible == Hash(base,subject) = Hash(0,subject) /\ environment = 0 /\ ~actionful
Init == /\ base \in {0,1} /\ subject \in {"A","B"}
        /\ environment \in {0,1} /\ actionful \in BOOLEAN /\ branch = base
        /\ phase = "query" /\ accepted = FALSE /\ receiptBase = 99 /\ published = FALSE
Advance == /\ phase \in {"query","resolved"} /\ branch = 0 /\ branch' = 1
           /\ UNCHANGED <<base,subject,environment,actionful,phase,accepted,receiptBase,published>>
Resolve == /\ phase = "query" /\ phase' = "resolved"
           /\ accepted' = CASE Mode = 1 -> environment = 0 /\ ~actionful
                               [] Mode = 2 -> Hash(base,subject) = 0 /\ ~actionful
                               [] Mode = 4 -> FALSE
                               [] OTHER -> Eligible
           /\ receiptBase' = IF Mode = 3 THEN 0 ELSE base
           /\ UNCHANGED <<base,subject,environment,actionful,branch,published>>
Publish == /\ phase = "resolved" /\ phase' = "done"
           /\ published' = (accepted /\ branch = base)
           /\ UNCHANGED <<base,subject,environment,actionful,branch,accepted,receiptBase>>
Next == Advance \/ Resolve \/ Publish
Spec == Init /\ [][Next]_vars /\ WF_vars(Next)
ValidFootprint == accepted => Eligible
RequestBound == accepted => receiptBase = base
PositiveReuse == phase \in {"resolved","done"} /\ Eligible => accepted
PublishBase == published => branch = base /\ receiptBase = base
Termination == <> (phase = "done")
=============================================================================
