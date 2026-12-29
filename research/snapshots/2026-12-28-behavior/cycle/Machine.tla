--------------------------- MODULE Machine ---------------------------
VARIABLES previous, event, current
vars == <<previous, event, current>>
Events == {"Pay", "Cancel", "Ship", "Refund", "Deliver"}
Terminal == {"Delivered", "Cancelled"}
Step(s,e) == CASE s = "Pending" /\ e = "Pay" -> "Paid"
    [] s = "Pending" /\ e = "Cancel" -> "Cancelled"
    [] s = "Pending" /\ e = "Ship" -> "Pending"
    [] s = "Pending" /\ e = "Refund" -> "Pending"
    [] s = "Pending" /\ e = "Deliver" -> "Pending"
    [] s = "Paid" /\ e = "Pay" -> "Paid"
    [] s = "Paid" /\ e = "Cancel" -> "Paid"
    [] s = "Paid" /\ e = "Ship" -> "Shipped"
    [] s = "Paid" /\ e = "Refund" -> "Pending"
    [] s = "Paid" /\ e = "Deliver" -> "Paid"
    [] s = "Shipped" /\ e = "Pay" -> "Shipped"
    [] s = "Shipped" /\ e = "Cancel" -> "Shipped"
    [] s = "Shipped" /\ e = "Ship" -> "Shipped"
    [] s = "Shipped" /\ e = "Refund" -> "Shipped"
    [] s = "Shipped" /\ e = "Deliver" -> "Delivered"
    [] s = "Delivered" /\ e = "Pay" -> "Delivered"
    [] s = "Delivered" /\ e = "Cancel" -> "Delivered"
    [] s = "Delivered" /\ e = "Ship" -> "Delivered"
    [] s = "Delivered" /\ e = "Refund" -> "Delivered"
    [] s = "Delivered" /\ e = "Deliver" -> "Delivered"
    [] s = "Cancelled" /\ e = "Pay" -> "Cancelled"
    [] s = "Cancelled" /\ e = "Cancel" -> "Cancelled"
    [] s = "Cancelled" /\ e = "Ship" -> "Cancelled"
    [] s = "Cancelled" /\ e = "Refund" -> "Cancelled"
    [] s = "Cancelled" /\ e = "Deliver" -> "Cancelled"
Expected(s,e) == CASE s = "Pending" /\ e = "Pay" -> "Paid"
    [] s = "Pending" /\ e = "Cancel" -> "Cancelled"
    [] s = "Pending" /\ e = "Ship" -> "Pending"
    [] s = "Pending" /\ e = "Refund" -> "Pending"
    [] s = "Pending" /\ e = "Deliver" -> "Pending"
    [] s = "Paid" /\ e = "Pay" -> "Paid"
    [] s = "Paid" /\ e = "Cancel" -> "Paid"
    [] s = "Paid" /\ e = "Ship" -> "Shipped"
    [] s = "Paid" /\ e = "Refund" -> "Pending"
    [] s = "Paid" /\ e = "Deliver" -> "Paid"
    [] s = "Shipped" /\ e = "Pay" -> "Shipped"
    [] s = "Shipped" /\ e = "Cancel" -> "Shipped"
    [] s = "Shipped" /\ e = "Ship" -> "Shipped"
    [] s = "Shipped" /\ e = "Refund" -> "Shipped"
    [] s = "Shipped" /\ e = "Deliver" -> "Delivered"
    [] s = "Delivered" /\ e = "Pay" -> "Delivered"
    [] s = "Delivered" /\ e = "Cancel" -> "Delivered"
    [] s = "Delivered" /\ e = "Ship" -> "Delivered"
    [] s = "Delivered" /\ e = "Refund" -> "Delivered"
    [] s = "Delivered" /\ e = "Deliver" -> "Delivered"
    [] s = "Cancelled" /\ e = "Pay" -> "Cancelled"
    [] s = "Cancelled" /\ e = "Cancel" -> "Cancelled"
    [] s = "Cancelled" /\ e = "Ship" -> "Cancelled"
    [] s = "Cancelled" /\ e = "Refund" -> "Cancelled"
    [] s = "Cancelled" /\ e = "Deliver" -> "Cancelled"
Init == /\ current = "Pending" /\ previous = current /\ event = ""
Next == \E e \in Events : /\ previous' = current /\ event' = e
                           /\ current' = Step(current,e)
Advance == Next /\ current' # current
Spec == Init /\ [][Next]_vars /\ WF_vars(Advance)
Conforms == IF event = "" THEN current = "Pending"
            ELSE current = Expected(previous,event)
TerminalStable == previous \in Terminal => current = previous
Completion == <>[](current \in Terminal)
=======================================================================
