"""H15 governance layer: governors, state, actions, harness.

    from modules.simulators.popula_dyn.ext.governance import (
        NullGovernor, RuleGovernor, OptimizerGovernor, governed_run)

    result = governed_run(NullGovernor(), config)       # H14 baseline control
    result = governed_run(RuleGovernor("planner"), config)

Everything is a scenario. Governors never write to economy or FireFlow.
"""
from modules.simulators.popula_dyn.ext.governance.actions import (
    FIELD_NOTE, REQUIRED_FIELDS, action_space, allocation_policy, make_action,
    policy_from_action, validate_action)
from modules.simulators.popula_dyn.ext.governance.config import (
    ARCHETYPES, BUDGET_CATEGORIES, DEFAULTS, RAILS, archetype, validate_config)
from modules.simulators.popula_dyn.ext.governance.governors import (
    AgentGovernorHook, Governor, HumanApprovalStub, NullGovernor,
    Observation, OptimizerGovernor, RuleGovernor)
from modules.simulators.popula_dyn.ext.governance.harness import (
    ExploitGovernor, evaluate, evaluation_record, store_evaluation, variants)
from modules.simulators.popula_dyn.ext.governance.model import (
    coordination_reachability, governed_run, observation_at)
from modules.simulators.popula_dyn.ext.governance.state import (
    GovernanceState, inequality_proxy)
from modules.simulators.popula_dyn.ext.governance import priors

__all__ = [
    "FIELD_NOTE", "REQUIRED_FIELDS", "action_space", "allocation_policy",
    "make_action", "policy_from_action", "validate_action", "ARCHETYPES",
    "BUDGET_CATEGORIES", "DEFAULTS", "RAILS", "archetype", "validate_config",
    "AgentGovernorHook", "Governor", "HumanApprovalStub", "NullGovernor",
    "Observation", "OptimizerGovernor", "RuleGovernor", "ExploitGovernor",
    "evaluate", "evaluation_record", "store_evaluation", "variants",
    "coordination_reachability", "governed_run", "observation_at",
    "GovernanceState", "inequality_proxy", "priors",
]
