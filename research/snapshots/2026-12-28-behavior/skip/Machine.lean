import Init
namespace Machine
inductive State where
  | vPending
  | vPaid
  | vShipped
  | vDelivered
  | vCancelled
  | vRefunded

inductive Event where
  | vPay
  | vCancel
  | vShip
  | vRefund
  | vDeliver

def step : State → Event → State
  | .vPending, .vPay => .vPaid
  | .vPending, .vCancel => .vCancelled
  | .vPending, .vShip => .vPending
  | .vPending, .vRefund => .vPending
  | .vPending, .vDeliver => .vPending
  | .vPaid, .vPay => .vPaid
  | .vPaid, .vCancel => .vPaid
  | .vPaid, .vShip => .vDelivered
  | .vPaid, .vRefund => .vRefunded
  | .vPaid, .vDeliver => .vPaid
  | .vShipped, .vPay => .vShipped
  | .vShipped, .vCancel => .vShipped
  | .vShipped, .vShip => .vShipped
  | .vShipped, .vRefund => .vShipped
  | .vShipped, .vDeliver => .vDelivered
  | .vDelivered, .vPay => .vDelivered
  | .vDelivered, .vCancel => .vDelivered
  | .vDelivered, .vShip => .vDelivered
  | .vDelivered, .vRefund => .vDelivered
  | .vDelivered, .vDeliver => .vDelivered
  | .vCancelled, .vPay => .vCancelled
  | .vCancelled, .vCancel => .vCancelled
  | .vCancelled, .vShip => .vCancelled
  | .vCancelled, .vRefund => .vCancelled
  | .vCancelled, .vDeliver => .vCancelled
  | .vRefunded, .vPay => .vRefunded
  | .vRefunded, .vCancel => .vRefunded
  | .vRefunded, .vShip => .vRefunded
  | .vRefunded, .vRefund => .vRefunded
  | .vRefunded, .vDeliver => .vRefunded
def expected : State → Event → State
  | .vPending, .vPay => .vPaid
  | .vPending, .vCancel => .vCancelled
  | .vPending, .vShip => .vPending
  | .vPending, .vRefund => .vPending
  | .vPending, .vDeliver => .vPending
  | .vPaid, .vPay => .vPaid
  | .vPaid, .vCancel => .vPaid
  | .vPaid, .vShip => .vShipped
  | .vPaid, .vRefund => .vRefunded
  | .vPaid, .vDeliver => .vPaid
  | .vShipped, .vPay => .vShipped
  | .vShipped, .vCancel => .vShipped
  | .vShipped, .vShip => .vShipped
  | .vShipped, .vRefund => .vShipped
  | .vShipped, .vDeliver => .vDelivered
  | .vDelivered, .vPay => .vDelivered
  | .vDelivered, .vCancel => .vDelivered
  | .vDelivered, .vShip => .vDelivered
  | .vDelivered, .vRefund => .vDelivered
  | .vDelivered, .vDeliver => .vDelivered
  | .vCancelled, .vPay => .vCancelled
  | .vCancelled, .vCancel => .vCancelled
  | .vCancelled, .vShip => .vCancelled
  | .vCancelled, .vRefund => .vCancelled
  | .vCancelled, .vDeliver => .vCancelled
  | .vRefunded, .vPay => .vRefunded
  | .vRefunded, .vCancel => .vRefunded
  | .vRefunded, .vShip => .vRefunded
  | .vRefunded, .vRefund => .vRefunded
  | .vRefunded, .vDeliver => .vRefunded
def initial : State := .vPending
def required : State := .vPending

theorem start_ok : initial = required := by rfl
theorem step_ok (s : State) (e : Event) : step s e = expected s e := by
  cases s <;> cases e <;> rfl

def run (f : State → Event → State) (s : State) (es : List Event) : State :=
  es.foldl f s

theorem all_traces (es : List Event) :
    run step initial es = run expected required es := by
  suffices h : ∀ (s : State), run step s es = run expected s es by
    rw [start_ok, h]
  induction es with
  | nil => intro s; rfl
  | cons e es ih =>
    intro s
    change run step (step s e) es = run expected (expected s e) es
    rw [step_ok, ih]

#print axioms start_ok
#print axioms step_ok
#print axioms all_traces
end Machine
