
from dataclasses import dataclass
from enum import Enum


class TruthValue(Enum):
    TRUE = "true"
    FALSE = "false"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Fact:
    """A known assertion about the fictional world."""
    predicate: str
    arguments: tuple[str, ...]
    truth_value: TruthValue = TruthValue.TRUE

    def __post_init__(self):
        object.__setattr__(self, "arguments", tuple(self.arguments))

        if not isinstance(self.predicate, str) or not self.predicate.strip():
            raise ValueError("Fact predicate cannot be empty")

        if any(
            not isinstance(arg, str) or not arg.strip()
            for arg in self.arguments
        ):
            raise ValueError("Fact arguments must be non-empty strings")

        if not isinstance(self.truth_value, TruthValue):
            raise ValueError("Invalid truth value")

        if self.truth_value == TruthValue.UNKNOWN:
            raise ValueError(
                "Unknown information should be represented by the absence of a fact"
            )


@dataclass(frozen=True)
class FactPattern:
    """A pattern used to search for matching facts.

    Arguments beginning with '?' represent variables.
    """
    predicate: str
    arguments: tuple[str, ...]

    def __post_init__(self):
        object.__setattr__(self, "arguments", tuple(self.arguments))

        if not isinstance(self.predicate, str) or not self.predicate.strip():
            raise ValueError("Pattern predicate cannot be empty")

        for argument in self.arguments:
            if not isinstance(argument, str) or not argument.strip():
                raise ValueError("Pattern arguments must be non-empty strings")

            if argument.startswith("?") and not argument[1:].isidentifier():
                raise ValueError("Pattern variables must have valid names")

    def match(self, fact: Fact) -> dict[str, str] | None:
        """Return variable bindings if the fact matches, otherwise None."""
        if self.predicate != fact.predicate:
            return None

        if len(self.arguments) != len(fact.arguments):
            return None

        bindings = {}

        for pattern_arg, fact_arg in zip(self.arguments, fact.arguments):
            if pattern_arg.startswith("?"):
                variable = pattern_arg[1:]

                if variable in bindings and bindings[variable] != fact_arg:
                    return None

                bindings[variable] = fact_arg

            elif pattern_arg != fact_arg:
                return None

        return bindings


@dataclass(frozen=True)
class FactTemplate:
    """A template used to construct a new fact from variable bindings."""
    predicate: str
    arguments: tuple[str, ...]

    def __post_init__(self):
        object.__setattr__(self, "arguments", tuple(self.arguments))

        if not isinstance(self.predicate, str) or not self.predicate.strip():
            raise ValueError("Template predicate cannot be empty")

        for argument in self.arguments:
            if not isinstance(argument, str) or not argument.strip():
                raise ValueError("Template arguments must be non-empty strings")

            if argument.startswith("?") and not argument[1:].isidentifier():
                raise ValueError("Template variables must have valid names")

    def instantiate(self, bindings: dict[str, str]) -> Fact:
        """Construct a fact using the supplied variable bindings."""
        resolved_arguments = []

        for argument in self.arguments:
            if argument.startswith("?"):
                variable = argument[1:]

                if variable not in bindings:
                    raise ValueError(
                        f"Missing binding for variable: {variable}"
                    )

                resolved_arguments.append(bindings[variable])
            else:
                resolved_arguments.append(argument)

        return Fact(
            predicate=self.predicate,
            arguments=tuple(resolved_arguments)
        )
