import Init

namespace LoboWorkflow
structure Input where
  baseMatches : Bool
  outputVacant : Bool
  preservesIds : Bool
  staticValid : Bool
  deriving DecidableEq

structure Receipt where
  checked : Bool
  deriving DecidableEq

def author (i : Input) : Option Receipt :=
  if i.baseMatches && i.outputVacant then
    some { checked := i.preservesIds && i.staticValid }
  else none

theorem stale_cannot_publish (i : Input) (h : i.baseMatches = false) : author i = none := by
  simp [author, h]

theorem occupied_cannot_publish (i : Input) (h : i.outputVacant = false) : author i = none := by
  simp [author, h]

theorem checked_requires_identity_and_static_check (i : Input)
    (h : author i = some { checked := true }) :
    i.preservesIds = true ∧ i.staticValid = true := by
  cases i with
  | mk base vacant ids valid =>
    cases base <;> cases vacant <;> cases ids <;> cases valid <;> simp_all [author]

theorem matching_vacant_input_gets_a_receipt (i : Input)
    (b : i.baseMatches = true) (v : i.outputVacant = true) :
    author i = some { checked := i.preservesIds && i.staticValid } := by
  simp [author, b, v]

structure State where
  original : List Nat
  draft : Option Receipt

def finish (s : State) (i : Input) : State := { s with draft := author i }

theorem originals_preserved (s : State) (i : Input) :
    (finish s i).original = s.original := by rfl

structure Facts where
  signature : Nat
  actions : List Nat
  contracts : List Nat
  deriving DecidableEq

def context (f : Facts) (fits : Bool) : Option Facts := if fits then some { f with contracts := [] } else none

theorem context_has_complete_facts (f : Facts) (fits : Bool) (got : Facts)
    (h : context f fits = some got) : got = f := by
  cases fits <;> simp_all [context]

#print axioms checked_requires_identity_and_static_check
#print axioms originals_preserved
#print axioms context_has_complete_facts
end LoboWorkflow
