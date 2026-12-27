------------------------- MODULE ResourceScope -------------------------
EXTENDS Naturals, Sequences, FiniteSets, TLC
CONSTANT Mode
VARIABLES phase, acquired, pending, attempted, result, closedErrors
vars == <<phase, acquired, pending, attempted, result, closedErrors>>
Init == /\ phase = "acquire" /\ acquired = 0 /\ pending = <<>>
        /\ attempted = <<>> /\ result = "ok" /\ closedErrors = <<>>
Acquire == /\ phase = "acquire" /\ acquired < 2
           /\ acquired' = acquired + 1
           /\ pending' = <<acquired+1>> \o pending
           /\ UNCHANGED <<phase, attempted, result, closedErrors>>
AcquireFail == /\ phase = "acquire" /\ acquired < 2
               /\ phase' = "unwind" /\ result' = "acquire-error"
               /\ UNCHANGED <<acquired, pending, attempted, closedErrors>>
Body == /\ phase = "acquire" /\ acquired = 2
        /\ \E outcome \in {"ok", "body-error"}:
             /\ result' = outcome
             /\ phase' = IF Mode = 1 /\ outcome = "body-error" THEN "done" ELSE "unwind"
        /\ UNCHANGED <<acquired, pending, attempted, closedErrors>>
Close == /\ phase = "unwind" /\ Len(pending) > 0
         /\ LET item == IF Mode = 2 THEN pending[Len(pending)] ELSE Head(pending)
                rest == IF Mode = 2 THEN SubSeq(pending, 1, Len(pending)-1) ELSE Tail(pending)
            IN /\ pending' = rest /\ attempted' = Append(attempted, item)
               /\ \E failed \in BOOLEAN:
                    /\ result' = IF failed THEN (IF item = 1 THEN "close-1" ELSE "close-2") ELSE result
                    /\ closedErrors' = IF failed THEN Append(closedErrors, IF item = 1 THEN "close-1" ELSE "close-2") ELSE closedErrors
         /\ UNCHANGED <<phase, acquired>>
Finish == /\ phase = "unwind" /\ pending = <<>> /\ phase' = "done"
          /\ UNCHANGED <<acquired, pending, attempted, result, closedErrors>>
Next == Acquire \/ AcquireFail \/ Body \/ Close \/ Finish
Spec == Init /\ [][Next]_vars /\ WF_vars(Next)
NoDuplicateAttempt == Cardinality({attempted[i] : i \in 1..Len(attempted)}) = Len(attempted)
Lifo == \A i \in 1..Len(attempted): attempted[i] = acquired-i+1
ExitDrained == phase = "done" => pending = <<>> /\ Len(attempted) = acquired
CloseErrorPrecedence == closedErrors # <<>> => result = closedErrors[Len(closedErrors)]
Termination == <> (phase = "done")
=============================================================================
