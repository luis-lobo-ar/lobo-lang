----------------------- MODULE ProviderAuthority -----------------------
EXTENDS Naturals, FiniteSets, TLC
CONSTANT Mode
VARIABLES root, requested, declared, action, grant, phase, osCalls, admitted
vars == <<root, requested, declared, action, grant, phase, osCalls, admitted>>
Actions == {"clock", "random"}
Eligible == requested \subseteq root /\ action \in declared /\ action \in requested
Init == /\ root \in SUBSET Actions /\ requested \in SUBSET Actions
        /\ declared \in SUBSET Actions /\ action \in Actions
        /\ grant = {} /\ phase = "bind" /\ osCalls = {} /\ admitted = FALSE
Bind == /\ phase = "bind"
        /\ grant' = IF Mode = 1 \/ requested \subseteq root THEN requested ELSE {}
        /\ phase' = "call"
        /\ UNCHANGED <<root, requested, declared, action, osCalls, admitted>>
Call == /\ phase = "call" /\ phase' = "done"
        /\ LET allowed == action \in grant /\ (Mode = 2 \/ action \in declared) /\ Mode # 3
            IN /\ admitted' = allowed /\ osCalls' = IF allowed THEN {action} ELSE {}
        /\ UNCHANGED <<root, requested, declared, action, grant>>
Next == Bind \/ Call
Spec == Init /\ [][Next]_vars /\ WF_vars(Next)
NoMint == grant \subseteq root
DeclaredNativeCalls == osCalls \subseteq declared
AuthorizedNativeCalls == osCalls \subseteq root
PositiveService == phase = "done" /\ Eligible => admitted
Termination == <> (phase = "done")
=============================================================================
