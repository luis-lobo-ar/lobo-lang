import Init
namespace Study

def accepted (complete correct preserved : Bool) (commands requests : Nat) : Bool :=
  complete && correct && preserved && decide (commands <= 16) && decide (requests <= 6)

theorem timeout_rejected (correct preserved : Bool) (commands requests : Nat) :
    accepted false correct preserved commands requests = false := by simp [accepted]

theorem request_limit (complete correct preserved : Bool) (commands requests : Nat)
    (h : 6 < requests) : accepted complete correct preserved commands requests = false := by
  simp [accepted, Nat.not_le_of_lt h]

theorem positive : accepted true true true 16 6 = true := by rfl

def contextAllowed (tools : Bool) : Bool := tools

theorem control_no_context : contextAllowed false = false := by rfl

#print axioms timeout_rejected
#print axioms request_limit
#print axioms positive
#print axioms control_no_context
end Study
