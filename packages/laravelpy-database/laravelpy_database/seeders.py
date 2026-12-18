"""LaravelPy Seeders and Factories."""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Type, TypeVar, Union
from dataclasses import dataclass, field
import copy
import random
import uuid
import ulid
from datetime import datetime

# Local imports
import sys
import os
_this_dir = os.path.dirname(os.path.abspath(__file__))
_parent_dir = os.path.dirname(_this_dir)
if _parent_dir not in sys.path:
    sys.path.insert(0, _parent_dir)

from .eloquent import Model, Collection


T = TypeVar("T", bound=Model)


class Seeder:
    """
    LaravelPy Seeder.

    Base class for database seeders.
    """

    def __init__(self) -> None:
        self._factory: Optional["Factory"] = None

    def run(self) -> None:
        """Run the seeder."""
        raise NotImplementedError

    def call(self, seeder: Type["Seeder"]) -> None:
        """Call another seeder."""
        seeder_instance = seeder()
        seeder_instance.run()

    def call_silent(self, seeder: Type["Seeder"]) -> None:
        """Call another seeder silently (no output)."""
        self.call(seeder)

    @property
    def factory(self) -> "Factory":
        """Get a factory instance."""
        if self._factory is None:
            self._factory = Factory()
        return self._factory


class DatabaseSeeder(Seeder):
    """Main database seeder."""

    def run(self) -> None:
        """Run all seeders."""
        # Override in application to define seeding order
        pass


@dataclass
class FactoryState:
    """State for a factory definition."""
    model: Type[T]
    definition: Callable[[], Dict[str, Any]]
    states: Dict[str, Callable[[Dict[str, Any]], Dict[str, Any]]] = field(default_factory=dict)
    callbacks: List[Callable[[T], None]] = field(default_factory=list)
    sequences: List[Callable[[int], Dict[str, Any]]] = field(default_factory=list)


class Factory:
    """
    LaravelPy Factory.

    Generates model instances with fake data.
    """

    def __init__(self) -> None:
        self._definitions: Dict[str, FactoryState] = {}
        self._faker = None

    @property
    def faker(self):
        """Get Faker instance."""
        if self._faker is None:
            try:
                from faker import Faker
                self._faker = Faker()
            except ImportError:
                # Fallback minimal faker
                self._faker = SimpleFaker()
        return self._faker

    def define(self, model: Type[T], callback: Callable[[], Dict[str, Any]]) -> "Factory":
        """Define a factory for a model."""
        self._definitions[model.__name__] = FactoryState(model=model, definition=callback)
        return self

    def state(self, name: str, callback: Callable[[Dict[str, Any]], Dict[str, Any]]) -> "Factory":
        """Define a state modification."""
        # This would be attached to the last defined model
        for state in self._definitions.values():
            state.states[name] = callback
        return self

    def after_making(self, callback: Callable[[T], None]) -> "Factory":
        """Register a callback after making."""
        for state in self._definitions.values():
            state.callbacks.append(callback)
        return self

    def after_creating(self, callback: Callable[[T], None]) -> "Factory":
        """Register a callback after creating."""
        return self.after_making(callback)

    def sequence(self, callback: Callable[[int], Dict[str, Any]]) -> "Factory":
        """Define a sequence for generating unique values."""
        for state in self._definitions.values():
            state.sequences.append(callback)
        return self

    def make(self, model: Union[Type[T], str], attributes: Dict[str, Any] = None, count: int = 1) -> Union[T, List[T]]:
        """Make model instances without saving."""
        if isinstance(model, str):
            model_class = self._resolve_model(model)
        else:
            model_class = model

        attributes = attributes or {}
        results = []

        state = self._definitions.get(model_class.__name__)
        if not state:
            # Try to find by model class
            for s in self._definitions.values():
                if s.model == model_class:
                    state = s
                    break

        if not state:
            raise ValueError(f"No factory defined for {model_class.__name__}")

        for i in range(count):
            # Build attributes
            item_attributes = copy.deepcopy(state.definition())

            # Apply sequences
            for seq in state.sequences:
                seq_attrs = seq(i)
                item_attributes.update(seq_attrs)

            # Apply explicit attributes
            item_attributes.update(attributes)

            # Create model instance
            instance = model_class(item_attributes)

            # Run callbacks
            for callback in state.callbacks:
                callback(instance)

            results.append(instance)

        return results[0] if count == 1 else results

    def create(self, model: Union[Type[T], str], attributes: Dict[str, Any] = None, count: int = 1) -> Union[T, List[T]]:
        """Create and save model instances."""
        instances = self.make(model, attributes, count)

        if isinstance(instances, list):
            for instance in instances:
                instance.save()
        else:
            instances.save()

        return instances

    def _resolve_model(self, name: str) -> Type[T]:
        """Resolve model class by name."""
        # In a real implementation, this would resolve from container or namespace
        try:
            return globals()[name]
        except KeyError:
            raise ValueError(f"Model {name} not found")


class SimpleFaker:
    """Minimal faker implementation when faker is not available."""

    def name(self) -> str:
        return "John Doe"

    def email(self) -> str:
        return "john@example.com"

    def password(self) -> str:
        return "password"

    def text(self, max_nb_chars: int = 200) -> str:
        return "Lorem ipsum dolor sit amet."

    def sentence(self, nb_words: int = 6) -> str:
        return "This is a sample sentence."

    def paragraph(self, nb_sentences: int = 3) -> str:
        return "This is a sample paragraph with multiple sentences."

    def word(self) -> str:
        return "sample"

    def words(self, nb: int = 3) -> List[str]:
        return ["sample", "words", "here"]

    def random_number(self, digits: int = 5) -> int:
        return random.randint(10**(digits-1), 10**digits - 1)

    def random_int(self, min: int = 0, max: int = 9999) -> int:
        return random.randint(min, max)

    def random_element(self, elements: List[Any]) -> Any:
        return random.choice(elements)

    def boolean(self, chance_of_getting_true: int = 50) -> bool:
        return random.randint(1, 100) <= chance_of_getting_true

    def date_time(self) -> datetime:
        return datetime.now()

    def date(self) -> str:
        return datetime.now().strftime("%Y-%m-%d")

    def time(self) -> str:
        return datetime.now().strftime("%H:%M:%S")

    def uuid(self) -> str:
        return str(uuid.uuid4())

    def ulid(self) -> str:
        return str(ulid.new())

    def phone_number(self) -> str:
        return "+1-555-123-4567"

    def address(self) -> str:
        return "123 Main St, City, State"

    def city(self) -> str:
        return "Sample City"

    def state(self) -> str:
        return "CA"

    def country(self) -> str:
        return "USA"

    def postcode(self) -> str:
        return "12345"

    def company(self) -> str:
        return "Sample Company"

    def job(self) -> str:
        return "Software Engineer"

    def user_name(self) -> str:
        return "johndoe"

    def slug(self, words: int = 3) -> str:
        return "-".join(self.words(words))

    def domain_name(self) -> str:
        return "example.com"

    def url(self) -> str:
        return "https://example.com"

    def ipv4(self) -> str:
        return ".".join(str(random.randint(1, 254)) for _ in range(4))

    def mac_address(self) -> str:
        return ":".join(f"{random.randint(0, 255):02x}" for _ in range(6))


# Global factory instance
_factory: Optional[Factory] = None


def factory() -> Factory:
    """Get the global factory instance."""
    global _factory
    if _factory is None:
        _factory = Factory()
    return _factory


# Convenience methods for common patterns
def make(model: Union[Type[T], str], attributes: Dict[str, Any] = None, count: int = 1) -> Union[T, List[T]]:
    """Make model instances using factory."""
    return factory().make(model, attributes, count)


def create(model: Union[Type[T], str], attributes: Dict[str, Any] = None, count: int = 1) -> Union[T, List[T]]:
    """Create and save model instances using factory."""
    return factory().create(model, attributes, count)


# Example factory definitions (for documentation/reference)
class ExampleFactories:
    """Example factory definitions for reference."""

    @staticmethod
    def user_factory(faker: SimpleFaker) -> Callable[[], Dict[str, Any]]:
        """User factory example."""
        return lambda: {
            "name": faker.name(),
            "email": faker.unique.email(),
            "password": "password",  # Would be hashed in real app
            "email_verified_at": faker.date_time(),
        }

    @staticmethod
    def post_factory(faker: SimpleFaker) -> Callable[[], Dict[str, Any]]:
        """Post factory example."""
        return lambda: {
            "title": faker.sentence(),
            "content": faker.paragraph(),
            "user_id": None,  # Would be set via relationship
            "published_at": faker.boolean() and faker.date_time() or None,
        }