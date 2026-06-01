"""Pydantic schemas for the Formulator node output."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class VariableSpec(BaseModel):
    name: str
    var_type: Literal["int", "bool", "interval"] = "int"
    lower_bound: int | None = None
    upper_bound: int | None = None
    description: str = ""


class ConstraintSpec(BaseModel):
    name: str
    expression: str
    sense: Literal["<=", ">=", "=="] = "<="
    rhs: int | float
    description: str = ""


class ObjectiveSpec(BaseModel):
    sense: Literal["minimize", "maximize"] = "minimize"
    expression: str
    description: str = ""


class StructuredOptimizationModel(BaseModel):
    """Merged baseline parameters + natural-language refinements."""

    problem_type: Literal["routing", "scheduling", "assignment", "custom"] = "scheduling"
    variables: list[VariableSpec] = Field(default_factory=list)
    constraints: list[ConstraintSpec] = Field(default_factory=list)
    objective: ObjectiveSpec | None = None
    parameters: dict[str, Any] = Field(default_factory=dict)
    data_summary: str = ""
    notes: str = ""
