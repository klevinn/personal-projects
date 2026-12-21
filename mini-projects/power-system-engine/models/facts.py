
from dataclasses import dataclass
from enum import Enum


class TruthValue(Enum):
    TRUE = "true"
    FALSE = "false"
    UNKNOWN = "unknown"


def _normalise_arguments(arguments, label):
    """Convert valid argument iterables to tuples."""
    if isinstance(arguments, (str, bytes)):
        raise ValueError(f"{label} arguments must be an iterable of strings, not a string")

    try:
        normalised = tuple(arguments)
    except TypeError as exc:
        raise ValueError(f"{label} arguments must be iterable") from exc

    if any(
        not isinstance(argument, str) or not argument.strip()
        for argument in normalised
    ):
        raise ValueError(f"{label} arguments must be non-empty strings")

    return normalised


def _validate_predicate(predicate, label):
    if not isinstance(predicate, str) or not predicate.strip():
        raise ValueError(f"{label} predicate cannot be empty")


def _validate_pattern_arguments(arguments, label):
    for argument in arguments:
        if argument.startswith("?") and not argument[1:].isidentifier():
            raise ValueError(f"{label} variables must have valid names")


@dataclass(frozen=True)
class Fact:
    """A known assertion about the fictional world."""
    predicate: str
    arguments: tuple[str, ...]
    truth_value: TruthValue = TruthValue.TRUE

    def __post_init__(self):
        _validate_predicate(self.predicate, "Fact")

        object.__setattr__(
            self,
            "arguments",
            _normalise_arguments(self.arguments, "Fact"),
        )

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
        _validate_predicate(self.predicate, "Pattern")

        arguments = _normalise_arguments(self.arguments, "Pattern")
        _validate_pattern_arguments(arguments, "Pattern")

        object.__setattr__(self, "arguments", arguments)

    def match(self, fact: Fact) -> dict[str, str] | None:
        """Return variable bindings if the fact matches, otherwise None."""
        if not isinstance(fact, Fact):
            raise TypeError("FactPattern.match requires a Fact instance")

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
        _validate_predicate(self.predicate, "Template")

        arguments = _normalise_arguments(self.arguments, "Template")
        _validate_pattern_arguments(arguments, "Template")

        object.__setattr__(self, "arguments", arguments)

    def instantiate(self, bindings: dict[str, str]) -> Fact:
        """Construct a fact using the supplied variable bindings."""
        if not isinstance(bindings, dict):
            raise TypeError("Bindings must be a dictionary")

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
            arguments=tuple(resolved_arguments),
        )
