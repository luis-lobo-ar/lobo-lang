import Std
namespace Contracts
theorem f0_witness  : ((((12 : Int) ≥ (0 : Int)) ∧ ((5 : Int) ≥ (0 : Int))) ∧ ((5 : Int) ≤ (12 : Int))) := by decide
#print axioms f0_witness
theorem f0_pre_range (x0 x1 : Int) (bounds : ((-9223372036854775808 : Int) ≤ x0 ∧ x0 ≤ 9223372036854775807) ∧ ((-9223372036854775808 : Int) ≤ x1 ∧ x1 ≤ 9223372036854775807)) : True := by trivial
#print axioms f0_pre_range
theorem f0_body_range (x0 x1 : Int) (bounds : ((-9223372036854775808 : Int) ≤ x0 ∧ x0 ≤ 9223372036854775807) ∧ ((-9223372036854775808 : Int) ≤ x1 ∧ x1 ≤ 9223372036854775807)) (pre : (((x0 ≥ (0 : Int)) ∧ (x1 ≥ (0 : Int))) ∧ (x1 ≤ x0))) : ((-9223372036854775808 : Int) ≤ (x0 - x1) ∧ (x0 - x1) ≤ 9223372036854775807) := by omega
#print axioms f0_body_range
theorem f0_post_range (x0 x1 : Int) (bounds : ((-9223372036854775808 : Int) ≤ x0 ∧ x0 ≤ 9223372036854775807) ∧ ((-9223372036854775808 : Int) ≤ x1 ∧ x1 ≤ 9223372036854775807)) (pre : (((x0 ≥ (0 : Int)) ∧ (x1 ≥ (0 : Int))) ∧ (x1 ≤ x0))) : (((x0 - x1) ≥ (0 : Int)) → (((-9223372036854775808 : Int) ≤ ((x0 - x1) + x1) ∧ ((x0 - x1) + x1) ≤ 9223372036854775807))) := by omega
#print axioms f0_post_range
theorem f0_postcondition (x0 x1 : Int) (bounds : ((-9223372036854775808 : Int) ≤ x0 ∧ x0 ≤ 9223372036854775807) ∧ ((-9223372036854775808 : Int) ≤ x1 ∧ x1 ≤ 9223372036854775807)) (pre : (((x0 ≥ (0 : Int)) ∧ (x1 ≥ (0 : Int))) ∧ (x1 ≤ x0))) : (((x0 - x1) ≥ (0 : Int)) ∧ (((x0 - x1) + x1) = x0)) := by omega
#print axioms f0_postcondition
theorem f1_witness  : ((((10 : Int) ≥ (0 : Int)) ∧ ((2 : Int) > (0 : Int))) ∧ ((10 : Int) ≤ ((9223372036854775807 : Int) - (2 : Int)))) := by decide
#print axioms f1_witness
theorem f1_pre_range (x0 x1 : Int) (bounds : ((-9223372036854775808 : Int) ≤ x0 ∧ x0 ≤ 9223372036854775807) ∧ ((-9223372036854775808 : Int) ≤ x1 ∧ x1 ≤ 9223372036854775807)) : (((x0 ≥ (0 : Int)) ∧ (x1 > (0 : Int))) → (((-9223372036854775808 : Int) ≤ ((9223372036854775807 : Int) - x1) ∧ ((9223372036854775807 : Int) - x1) ≤ 9223372036854775807))) := by omega
#print axioms f1_pre_range
theorem f1_body_range (x0 x1 : Int) (bounds : ((-9223372036854775808 : Int) ≤ x0 ∧ x0 ≤ 9223372036854775807) ∧ ((-9223372036854775808 : Int) ≤ x1 ∧ x1 ≤ 9223372036854775807)) (pre : (((x0 ≥ (0 : Int)) ∧ (x1 > (0 : Int))) ∧ (x0 ≤ ((9223372036854775807 : Int) - x1)))) : ((-9223372036854775808 : Int) ≤ (x0 + x1) ∧ (x0 + x1) ≤ 9223372036854775807) ∧ ((-9223372036854775808 : Int) ≤ ((x0 + x1) + (1 : Int)) ∧ ((x0 + x1) + (1 : Int)) ≤ 9223372036854775807) ∧ ((-9223372036854775808 : Int) ≤ (((x0 + x1) + (1 : Int)) - (1 : Int)) ∧ (((x0 + x1) + (1 : Int)) - (1 : Int)) ≤ 9223372036854775807) := by omega
#print axioms f1_body_range
theorem f1_post_range (x0 x1 : Int) (bounds : ((-9223372036854775808 : Int) ≤ x0 ∧ x0 ≤ 9223372036854775807) ∧ ((-9223372036854775808 : Int) ≤ x1 ∧ x1 ≤ 9223372036854775807)) (pre : (((x0 ≥ (0 : Int)) ∧ (x1 > (0 : Int))) ∧ (x0 ≤ ((9223372036854775807 : Int) - x1)))) : (((((x0 + x1) + (1 : Int)) - (1 : Int)) > x0) → (((-9223372036854775808 : Int) ≤ ((((x0 + x1) + (1 : Int)) - (1 : Int)) - x1) ∧ ((((x0 + x1) + (1 : Int)) - (1 : Int)) - x1) ≤ 9223372036854775807))) := by omega
#print axioms f1_post_range
theorem f1_postcondition (x0 x1 : Int) (bounds : ((-9223372036854775808 : Int) ≤ x0 ∧ x0 ≤ 9223372036854775807) ∧ ((-9223372036854775808 : Int) ≤ x1 ∧ x1 ≤ 9223372036854775807)) (pre : (((x0 ≥ (0 : Int)) ∧ (x1 > (0 : Int))) ∧ (x0 ≤ ((9223372036854775807 : Int) - x1)))) : (((((x0 + x1) + (1 : Int)) - (1 : Int)) > x0) ∧ (((((x0 + x1) + (1 : Int)) - (1 : Int)) - x1) = x0)) := by omega
#print axioms f1_postcondition
end Contracts
