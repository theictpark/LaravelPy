"""LaravelPy Form Request Validation."""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Union, get_type_hints
import sys
import os
import importlib.util

# Load core modules
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _this_dir)

spec = importlib.util.spec_from_file_location('laravelpy_exceptions', os.path.join(_this_dir, 'exceptions.py'))
ex_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ex_mod)
ValidationException = ex_mod.ValidationException

spec = importlib.util.spec_from_file_location('laravelpy_responses', os.path.join(_this_dir, 'responses.py'))
res_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(res_mod)
JsonResponse = res_mod.JsonResponse

spec = importlib.util.spec_from_file_location('laravelpy_container', os.path.join(_this_dir, 'container.py'))
container_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(container_mod)
Container = container_mod.Container


class ValidationRule:
    """Base class for validation rules."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        pass

    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        """Check if the validation passes."""
        raise NotImplementedError

    def message(self, attribute: str) -> str:
        """Get the validation error message."""
        return f"The {attribute} is invalid."


class RequiredRule(ValidationRule):
    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        if value is None:
            return False
        if isinstance(value, str) and value.strip() == "":
            return False
        if isinstance(value, (list, dict)) and len(value) == 0:
            return False
        return True

    def message(self, attribute: str) -> str:
        return f"The {attribute} field is required."


class StringRule(ValidationRule):
    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        return isinstance(value, str)

    def message(self, attribute: str) -> str:
        return f"The {attribute} must be a string."


class IntegerRule(ValidationRule):
    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        if isinstance(value, int):
            return True
        if isinstance(value, str) and value.isdigit():
            return True
        return False

    def message(self, attribute: str) -> str:
        return f"The {attribute} must be an integer."


class EmailRule(ValidationRule):
    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        if not isinstance(value, str):
            return False
        import re
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, value))

    def message(self, attribute: str) -> str:
        return f"The {attribute} must be a valid email address."


class MinRule(ValidationRule):
    def __init__(self, min_value: Union[int, float]) -> None:
        self.min_value = min_value

    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        if isinstance(value, (int, float)):
            return value >= self.min_value
        if isinstance(value, str):
            return len(value) >= self.min_value
        if isinstance(value, (list, dict)):
            return len(value) >= self.min_value
        return False

    def message(self, attribute: str) -> str:
        return f"The {attribute} must be at least {self.min_value}."


class MaxRule(ValidationRule):
    def __init__(self, max_value: Union[int, float]) -> None:
        self.max_value = max_value

    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        if isinstance(value, (int, float)):
            return value <= self.max_value
        if isinstance(value, str):
            return len(value) <= self.max_value
        if isinstance(value, (list, dict)):
            return len(value) <= self.max_value
        return False

    def message(self, attribute: str) -> str:
        return f"The {attribute} must not be greater than {self.max_value}."


class BetweenRule(ValidationRule):
    def __init__(self, min_value: Union[int, float], max_value: Union[int, float]) -> None:
        self.min_value = min_value
        self.max_value = max_value

    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        if isinstance(value, (int, float)):
            return self.min_value <= value <= self.max_value
        if isinstance(value, str):
            return self.min_value <= len(value) <= self.max_value
        if isinstance(value, (list, dict)):
            return self.min_value <= len(value) <= self.max_value
        return False

    def message(self, attribute: str) -> str:
        return f"The {attribute} must be between {self.min_value} and {self.max_value}."


class InRule(ValidationRule):
    def __init__(self, values: List[Any]) -> None:
        self.values = values

    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        return value in self.values

    def message(self, attribute: str) -> str:
        return f"The selected {attribute} is invalid."


class RegexRule(ValidationRule):
    def __init__(self, pattern: str) -> None:
        self.pattern = pattern
        import re
        self._regex = re.compile(pattern)

    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        if not isinstance(value, str):
            return False
        return bool(self._regex.match(value))

    def message(self, attribute: str) -> str:
        return f"The {attribute} format is invalid."


class ConfirmedRule(ValidationRule):
    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        confirmed_key = f"{attribute}_confirmation"
        return data.get(confirmed_key) == value

    def message(self, attribute: str) -> str:
        return f"The {attribute} confirmation does not match."


class UniqueRule(ValidationRule):
    def __init__(self, table: str, column: Optional[str] = None, except_id: Any = None, except_column: str = "id") -> None:
        self.table = table
        self.column = column
        self.except_id = except_id
        self.except_column = except_column

    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        # In a real implementation, this would query the database
        # For now, we'll just return True (no DB connection)
        return True

    def message(self, attribute: str) -> str:
        return f"The {attribute} has already been taken."


class ExistsRule(ValidationRule):
    def __init__(self, table: str, column: Optional[str] = None, except_id: Any = None, except_column: str = "id") -> None:
        self.table = table
        self.column = column
        self.except_id = except_id
        self.except_column = except_column

    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        # In a real implementation, this would query the database
        return True

    def message(self, attribute: str) -> str:
        return f"The selected {attribute} is invalid."


class DateRule(ValidationRule):
    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        if isinstance(value, str):
            try:
                from datetime import datetime
                datetime.fromisoformat(value.replace('Z', '+00:00'))
                return True
            except Exception:
                return False
        return False

    def message(self, attribute: str) -> str:
        return f"The {attribute} is not a valid date."


class AfterRule(ValidationRule):
    def __init__(self, date: str) -> None:
        self.date = date

    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        try:
            from datetime import datetime
            value_dt = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
            compare_dt = datetime.fromisoformat(self.date.replace('Z', '+00:00'))
            return value_dt > compare_dt
        except Exception:
            return False

    def message(self, attribute: str) -> str:
        return f"The {attribute} must be a date after {self.date}."


class BeforeRule(ValidationRule):
    def __init__(self, date: str) -> None:
        self.date = date

    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        try:
            from datetime import datetime
            value_dt = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
            compare_dt = datetime.fromisoformat(self.date.replace('Z', '+00:00'))
            return value_dt < compare_dt
        except Exception:
            return False

    def message(self, attribute: str) -> str:
        return f"The {attribute} must be a date before {self.date}."


class FileRule(ValidationRule):
    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        # Check if it's a file-like object
        return hasattr(value, 'read') or hasattr(value, 'filename')

    def message(self, attribute: str) -> str:
        return f"The {attribute} must be a file."


class ImageRule(ValidationRule):
    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        if not hasattr(value, 'filename'):
            return False
        filename = getattr(value, 'filename', '')
        import mimetypes
        mime_type, _ = mimetypes.guess_type(filename)
        return mime_type and mime_type.startswith('image/')

    def message(self, attribute: str) -> str:
        return f"The {attribute} must be an image."


class MimesRule(ValidationRule):
    def __init__(self, mimes: List[str]) -> None:
        self.mimes = mimes

    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        if not hasattr(value, 'filename'):
            return False
        filename = getattr(value, 'filename', '')
        import mimetypes
        mime_type, _ = mimetypes.guess_type(filename)
        return mime_type in self.mimes if mime_type else False

    def message(self, attribute: str) -> str:
        return f"The {attribute} must be a file of type: {', '.join(self.mimes)}."


class NullableRule(ValidationRule):
    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        return value is None or value == ""

    def message(self, attribute: str) -> str:
        return f"The {attribute} must be nullable."


class UrlRule(ValidationRule):
    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        if not isinstance(value, str):
            return False
        import re
        pattern = r'^(https?|ftp)://[^\s/$.?#].[^\s]*$'
        return bool(re.match(pattern, value))

    def message(self, attribute: str) -> str:
        return f"The {attribute} must be a valid URL."


class UuidRule(ValidationRule):
    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        if not isinstance(value, str):
            return False
        import re
        pattern = r'^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$'
        return bool(re.match(pattern, value, re.IGNORECASE))

    def message(self, attribute: str) -> str:
        return f"The {attribute} must be a valid UUID."


class SameRule(ValidationRule):
    def __init__(self, other_field: str) -> None:
        self.other_field = other_field

    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        return data.get(self.other_field) == value

    def message(self, attribute: str) -> str:
        return f"The {attribute} and {self.other_field} must match."


class DifferentRule(ValidationRule):
    def __init__(self, other_field: str) -> None:
        self.other_field = other_field

    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        return data.get(self.other_field) != value

    def message(self, attribute: str) -> str:
        return f"The {attribute} and {self.other_field} must be different."


class AcceptedRule(ValidationRule):
    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        return value in [True, 1, '1', 'true', 'on', 'yes']

    def message(self, attribute: str) -> str:
        return f"The {attribute} must be accepted."


class RequiredIfRule(ValidationRule):
    def __init__(self, other_field: str, *values: Any) -> None:
        self.other_field = other_field
        self.values = values

    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        other_value = data.get(self.other_field)
        if other_value in self.values:
            # Required when other_field has any of the specified values
            if value is None:
                return False
            if isinstance(value, str) and value.strip() == "":
                return False
            if isinstance(value, (list, dict)) and len(value) == 0:
                return False
        return True

    def message(self, attribute: str) -> str:
        return f"The {attribute} field is required when {self.other_field} is {', '.join(str(v) for v in self.values)}."


class RequiredWithRule(ValidationRule):
    def __init__(self, *other_fields: str) -> None:
        self.other_fields = other_fields

    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        # Required if any of the other fields are present and not empty
        for field in self.other_fields:
            other_value = data.get(field)
            if other_value is not None and other_value != "":
                if value is None:
                    return False
                if isinstance(value, str) and value.strip() == "":
                    return False
                if isinstance(value, (list, dict)) and len(value) == 0:
                    return False
                break
        return True

    def message(self, attribute: str) -> str:
        return f"The {attribute} field is required when {', '.join(self.other_fields)} is present."


class RequiredWithoutRule(ValidationRule):
    def __init__(self, *other_fields: str) -> None:
        self.other_fields = other_fields

    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        # Required if any of the other fields are missing or empty
        for field in self.other_fields:
            other_value = data.get(field)
            if other_value is None or other_value == "":
                if value is None:
                    return False
                if isinstance(value, str) and value.strip() == "":
                    return False
                if isinstance(value, (list, dict)) and len(value) == 0:
                    return False
                break
        return True

    def message(self, attribute: str) -> str:
        return f"The {attribute} field is required when {', '.join(self.other_fields)} is not present."


class RequiredWithAllRule(ValidationRule):
    def __init__(self, *other_fields: str) -> None:
        self.other_fields = other_fields

    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        # Required if ALL of the other fields are present and not empty
        all_present = True
        for field in self.other_fields:
            other_value = data.get(field)
            if other_value is None or other_value == "":
                all_present = False
                break

        if all_present:
            if value is None:
                return False
            if isinstance(value, str) and value.strip() == "":
                return False
            if isinstance(value, (list, dict)) and len(value) == 0:
                return False
        return True

    def message(self, attribute: str) -> str:
        return f"The {attribute} field is required when {', '.join(self.other_fields)} are present."


class RequiredWithoutAllRule(ValidationRule):
    def __init__(self, *other_fields: str) -> None:
        self.other_fields = other_fields

    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        # Required if ALL of the other fields are missing or empty
        all_missing = True
        for field in self.other_fields:
            other_value = data.get(field)
            if other_value is not None and other_value != "":
                all_missing = False
                break

        if all_missing:
            if value is None:
                return False
            if isinstance(value, str) and value.strip() == "":
                return False
            if isinstance(value, (list, dict)) and len(value) == 0:
                return False
        return True

    def message(self, attribute: str) -> str:
        return f"The {attribute} field is required when {', '.join(self.other_fields)} are not present."


class FileMaxRule(ValidationRule):
    def __init__(self, max_kb: int) -> None:
        self.max_kb = max_kb

    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        # For uploaded files with size attribute
        if hasattr(value, 'size'):
            return value.size <= self.max_kb * 1024
        # For file-like objects with read/tell
        if hasattr(value, 'read') and hasattr(value, 'tell'):
            pos = value.tell()
            value.seek(0, 2)
            size = value.tell()
            value.seek(pos)
            return size <= self.max_kb * 1024
        return True

    def message(self, attribute: str) -> str:
        return f"The {attribute} must not be greater than {self.max_kb} kilobytes."


class FileMinRule(ValidationRule):
    def __init__(self, min_kb: int) -> None:
        self.min_kb = min_kb

    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        # For uploaded files with size attribute
        if hasattr(value, 'size'):
            return value.size >= self.min_kb * 1024
        # For file-like objects with read/tell
        if hasattr(value, 'read') and hasattr(value, 'tell'):
            pos = value.tell()
            value.seek(0, 2)
            size = value.tell()
            value.seek(pos)
            return size >= self.min_kb * 1024
        return True

    def message(self, attribute: str) -> str:
        return f"The {attribute} must be at least {self.min_kb} kilobytes."


class MimetypesRule(ValidationRule):
    def __init__(self, mimetypes: List[str]) -> None:
        self.mimetypes = mimetypes

    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        if not hasattr(value, 'filename'):
            return False
        filename = getattr(value, 'filename', '')
        import mimetypes as mimetypes_module
        mime_type, _ = mimetypes_module.guess_type(filename)
        return mime_type in self.mimetypes if mime_type else False

    def message(self, attribute: str) -> str:
        return f"The {attribute} must be a file of type: {', '.join(self.mimetypes)}."


class DimensionsRule(ValidationRule):
    def __init__(self, min_width: Optional[int] = None, max_width: Optional[int] = None, min_height: Optional[int] = None, max_height: Optional[int] = None, width: Optional[int] = None, height: Optional[int] = None, ratio: Optional[str] = None) -> None:
        self.min_width = min_width
        self.max_width = max_width
        self.min_height = min_height
        self.max_height = max_height
        self.width = width
        self.height = height
        self.ratio = ratio

    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        if not hasattr(value, 'filename'):
            return False
        # In a real implementation, this would read image dimensions
        # For now, return True (placeholder)
        return True

    def message(self, attribute: str) -> str:
        return f"The {attribute} has invalid image dimensions."


class AspectRatioRule(ValidationRule):
    def __init__(self, ratio: str) -> None:
        self.ratio = ratio

    def passes(self, attribute: str, value: Any, data: Dict[str, Any]) -> bool:
        if not hasattr(value, 'filename'):
            return False
        # In a real implementation, this would check image aspect ratio
        # For now, return True (placeholder)
        return True

    def message(self, attribute: str) -> str:
        return f"The {attribute} must have an aspect ratio of {self.ratio}."


# Rule registry
_RULE_CLASSES: Dict[str, type] = {
    'required': RequiredRule,
    'string': StringRule,
    'integer': IntegerRule,
    'email': EmailRule,
    'min': MinRule,
    'max': MaxRule,
    'between': BetweenRule,
    'in': InRule,
    'regex': RegexRule,
    'confirmed': ConfirmedRule,
    'unique': UniqueRule,
    'exists': ExistsRule,
    'date': DateRule,
    'after': AfterRule,
    'before': BeforeRule,
    'file': FileRule,
    'image': ImageRule,
    'mimes': MimesRule,
    'nullable': NullableRule,
    'url': UrlRule,
    'uuid': UuidRule,
    'same': SameRule,
    'different': DifferentRule,
    'accepted': AcceptedRule,
    'required_if': RequiredIfRule,
    'required_with': RequiredWithRule,
    'required_without': RequiredWithoutRule,
    'required_with_all': RequiredWithAllRule,
    'required_without_all': RequiredWithoutAllRule,
    'file_max': FileMaxRule,
    'file_min': FileMinRule,
    'mimetypes': MimetypesRule,
    'dimensions': DimensionsRule,
    'aspect_ratio': AspectRatioRule,
}


def make_rule(rule_string: str) -> ValidationRule:
    """Create a validation rule from a string like 'min:5' or 'in:foo,bar'."""
    if ':' not in rule_string:
        rule_class = _RULE_CLASSES.get(rule_string)
        if rule_class:
            return rule_class()
        raise ValueError(f"Unknown validation rule: {rule_string}")

    parts = rule_string.split(':', 1)
    rule_name = parts[0]
    rule_params = parts[1]

    rule_class = _RULE_CLASSES.get(rule_name)
    if not rule_class:
        raise ValueError(f"Unknown validation rule: {rule_name}")

    # Parse parameters
    if rule_name in ('in',):
        params = [p.strip() for p in rule_params.split(',')]
        return rule_class(params)
    elif rule_name in ('between',):
        parts = [float(p.strip()) for p in rule_params.split(',')]
        return rule_class(parts[0], parts[1])
    elif rule_name in ('min', 'max'):
        # These can be used for both numbers and files
        return rule_class(float(rule_params))
    elif rule_name in ('unique', 'exists'):
        # Format: unique:table,column,except_id,except_column
        params = [p.strip() for p in rule_params.split(',')]
        table = params[0] if params else None
        column = params[1] if len(params) > 1 else None
        except_id = params[2] if len(params) > 2 else None
        except_column = params[3] if len(params) > 3 else 'id'
        return rule_class(table, column, except_id, except_column)
    elif rule_name in ('regex', 'after', 'before', 'mimes', 'mimetypes'):
        # For rules with string params that may contain commas
        if rule_name in ('mimes', 'mimetypes'):
            params = [p.strip() for p in rule_params.split(',')]
            return rule_class(params)
        return rule_class(rule_params)
    elif rule_name in ('same', 'different'):
        return rule_class(rule_params)
    elif rule_name in ('required_if',):
        # Format: required_if:field,value1,value2,...
        params = [p.strip() for p in rule_params.split(',')]
        if len(params) < 2:
            raise ValueError(f"required_if requires at least field and one value: {rule_string}")
        return rule_class(params[0], *params[1:])
    elif rule_name in ('required_with', 'required_without', 'required_with_all', 'required_without_all'):
        # Format: required_with:field1,field2,...
        params = [p.strip() for p in rule_params.split(',')]
        return rule_class(*params)
    elif rule_name in ('dimensions',):
        # Format: dimensions:min_width=100,max_width=1000,min_height=50,max_height=500,width=100,height=100,ratio=16/9
        params = {}
        for param in rule_params.split(','):
            if '=' in param:
                key, value = param.split('=', 1)
                params[key.strip()] = value.strip()
        return rule_class(
            min_width=int(params.get('min_width')) if params.get('min_width') else None,
            max_width=int(params.get('max_width')) if params.get('max_width') else None,
            min_height=int(params.get('min_height')) if params.get('min_height') else None,
            max_height=int(params.get('max_height')) if params.get('max_height') else None,
            width=int(params.get('width')) if params.get('width') else None,
            height=int(params.get('height')) if params.get('height') else None,
            ratio=params.get('ratio') if params.get('ratio') else None,
        )
    elif rule_name in ('aspect_ratio',):
        return rule_class(rule_params)
    elif rule_name in ('file_max', 'file_min'):
        return rule_class(int(float(rule_params)))

    return rule_class()


class FormRequest:
    """
    LaravelPy Form Request.

    Encapsulates validation logic and authorization for HTTP requests.
    """

    def __init__(self) -> None:
        self._request: Any = None
        self._validated_data: Optional[Dict[str, Any]] = None
        self._validation_errors: Dict[str, List[str]] = {}
        self._rules: Dict[str, List[ValidationRule]] = {}
        self._messages: Dict[str, str] = {}
        self._attributes: Dict[str, str] = {}

    def set_request(self, request: Any) -> None:
        """Set the HTTP request to validate."""
        self._request = request

    def get_request(self) -> Any:
        """Get the HTTP request."""
        return self._request

    def authorize(self) -> bool:
        """
        Determine if the user is authorized to make this request.

        Override in subclasses to add authorization logic.
        """
        return True

    def rules(self) -> Dict[str, Union[str, List[str], List[ValidationRule]]]:
        """
        Get the validation rules for the request.

        Override in subclasses to define rules.

        Returns a dict mapping field names to rule strings, rule lists, or ValidationRule instances.
        """
        return {}

    def messages(self) -> Dict[str, str]:
        """
        Get custom validation messages.

        Override in subclasses to define custom messages.
        """
        return {}

    def attributes(self) -> Dict[str, str]:
        """
        Get custom attribute names for validation messages.

        Override in subclasses to define custom attribute names.
        """
        return {}

    def prepare_for_validation(self) -> None:
        """
        Prepare the request data for validation.

        Override to modify request data before validation.
        """
        pass

    def passed_validation(self) -> None:
        """
        Handle a passed validation attempt.

        Override to add logic after validation passes.
        """
        pass

    def failed_validation(self, errors: Dict[str, List[str]]) -> None:
        """
        Handle a failed validation attempt.

        Override to customize failed validation behavior.
        """
        pass

    def validation_data(self) -> Dict[str, Any]:
        """
        Get the data to validate.

        By default, returns the request's input data.
        """
        if self._request is None:
            return {}

        # Try to get data from various sources
        if hasattr(self._request, 'input'):
            return self._request.input()
        if hasattr(self._request, 'json'):
            return self._request.json()
        if hasattr(self._request, 'form'):
            return dict(self._request.form)
        if hasattr(self._request, 'body'):
            import json
            try:
                return json.loads(self._request.body)
            except Exception:
                return {}
        return {}

    def validate(self) -> Dict[str, Any]:
        """
        Validate the request data.

        :return: Validated data
        :raises ValidationException: If validation fails
        """
        # Check authorization
        if not self.authorize():
            from .exceptions import AuthorizationException
            raise AuthorizationException("This action is unauthorized.")

        # Prepare for validation
        self.prepare_for_validation()

        # Get data and rules
        data = self.validation_data()
        rules = self.rules()

        # Build rule objects
        self._build_rules(rules)

        # Load custom messages
        self._messages = self.messages()

        # Load custom attributes
        self._attributes = self.attributes()

        # Run validation
        errors = self._validate_data(data)

        if errors:
            self._validation_errors = errors
            self.failed_validation(errors)
            raise ValidationException("Validation failed", errors=errors)

        # Build validated_data preserving nested structure
        validated_data = {}
        for field in self._rules.keys():
            value = self._get_nested_value(data, field)
            if '.' in field:
                # For nested fields, build nested structure
                parts = field.split('.')
                target = validated_data
                for part in parts[:-1]:
                    if part not in target:
                        target[part] = {}
                    target = target[part]
                target[parts[-1]] = value
            else:
                validated_data[field] = value
        self._validated_data = validated_data
        self.passed_validation()
        return validated_data

    async def validate_async(self) -> Dict[str, Any]:
        """Async version of validate - for future async validators."""
        return self.validate()

    def _build_rules(self, rules: Dict[str, Union[str, List[str], List[ValidationRule]]]) -> None:
        """Convert rule definitions to ValidationRule objects."""
        for field, rule_def in rules.items():
            self._rules[field] = []

            if isinstance(rule_def, str):
                rule_def = [rule_def]

            if isinstance(rule_def, list):
                for rule_item in rule_def:
                    if isinstance(rule_item, ValidationRule):
                        self._rules[field].append(rule_item)
                    elif isinstance(rule_item, str):
                        # Handle pipe-separated rules like "required|email|max:255"
                        for rule_str in rule_item.split('|'):
                            if rule_str.strip():
                                self._rules[field].append(make_rule(rule_str.strip()))
                    else:
                        raise ValueError(f"Invalid rule type for {field}: {type(rule_item)}")
            elif isinstance(rule_def, ValidationRule):
                self._rules[field].append(rule_def)

    def _get_nested_value(self, data: Dict[str, Any], key: str) -> Any:
        """Get nested value from data using dot notation (e.g., 'user.name')."""
        parts = key.split('.')
        value: Any = data
        for part in parts:
            if isinstance(value, dict) and part in value:
                value = value[part]
            else:
                return None
        return value

    def _validate_data(self, data: Dict[str, Any]) -> Dict[str, List[str]]:
        """Validate data against rules."""
        errors: Dict[str, List[str]] = {}

        for field, rules in self._rules.items():
            value = self._get_nested_value(data, field)

            for rule in rules:
                if not rule.passes(field, value, data):
                    # Get custom message or default
                    rule_name = rule.__class__.__name__.lower().replace('rule', '')
                    # Handle special cases for rule names
                    if rule_name == 'requiredif':
                        rule_name = 'required_if'
                    elif rule_name == 'requiredwith':
                        rule_name = 'required_with'
                    elif rule_name == 'requiredwithout':
                        rule_name = 'required_without'
                    elif rule_name == 'requiredwithall':
                        rule_name = 'required_with_all'
                    elif rule_name == 'requiredwithoutall':
                        rule_name = 'required_without_all'
                    elif rule_name == 'filemax':
                        rule_name = 'max'
                    elif rule_name == 'filemin':
                        rule_name = 'min'
                    elif rule_name == 'mimetypes':
                        rule_name = 'mimetypes'
                    elif rule_name == 'dimensions':
                        rule_name = 'dimensions'
                    elif rule_name == 'aspectratio':
                        rule_name = 'aspect_ratio'
                    message_key = f"{field}.{rule_name}"
                    message = self._messages.get(message_key, rule.message(field))

                    # Replace :attribute with custom attribute name
                    attribute = self._attributes.get(field, field)
                    message = message.replace(':attribute', attribute)

                    if field not in errors:
                        errors[field] = []
                    errors[field].append(message)

        return errors

    def validated(self, key: Optional[str] = None, default: Any = None) -> Any:
        """
        Get the validated data.

        :param key: Specific key to retrieve (dot notation supported)
        :param default: Default value if key not found
        :return: Validated data or specific value
        """
        if self._validated_data is None:
            self.validate()

        if key is None:
            return self._validated_data

        # Support dot notation
        parts = key.split('.')
        value: Any = self._validated_data
        for part in parts:
            if isinstance(value, dict) and part in value:
                value = value[part]
            else:
                return default
        return value

    def safe(self, keys: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Get only the validated safe data.

        :param keys: Optional list of keys to include (dot notation supported)
        :return: Safe validated data
        """
        if self._validated_data is None:
            self.validate()

        if keys is None:
            return self._validated_data

        result = {}
        for key in keys:
            value = self.validated(key)
            if value is not None:
                # Set nested value
                parts = key.split('.')
                target = result
                for part in parts[:-1]:
                    if part not in target:
                        target[part] = {}
                    target = target[part]
                target[parts[-1]] = value

        return result

    def has(self, key: str) -> bool:
        """Check if validated data has a key."""
        return self.validated(key) is not None

    def errors(self) -> Dict[str, List[str]]:
        """Get validation errors."""
        return self._validation_errors

    def failed(self) -> bool:
        """Check if validation failed."""
        return bool(self._validation_errors)


class ValidatesRequests:
    """
    Trait for controllers to easily validate requests.

    Usage:
        class MyController(Controller, ValidatesRequests):
            def store(self, request):
                self.validate(request, {'email': 'required|email'})
    """

    def validate(self, request: Any, rules: Dict[str, Union[str, List[str]]], messages: Optional[Dict[str, str]] = None, attributes: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        """
        Validate a request with inline rules.

        :param request: The HTTP request
        :param rules: Validation rules
        :param messages: Custom messages
        :param attributes: Custom attributes
        :return: Validated data
        """
        # Create a dynamic form request
        class InlineFormRequest(FormRequest):
            def rules(self) -> Dict[str, Union[str, List[str]]]:
                return rules

            def messages(self) -> Dict[str, str]:
                return messages or {}

            def attributes(self) -> Dict[str, str]:
                return attributes or {}

        form_request = InlineFormRequest()
        form_request.set_request(request)
        return form_request.validate()

    def validate_async(self, request: Any, rules: Dict[str, Union[str, List[str]]], messages: Optional[Dict[str, str]] = None, attributes: Optional[Dict[str, str]] = None) -> Any:
        """Async version of validate."""
        return self.validate(request, rules, messages, attributes)


class ErrorBag:
    """
    Error bag for validation errors with named bags support.

    Laravel-style error bags allow multiple forms on the same page to have
    separate error collections.
    """

    def __init__(self, errors: Optional[Dict[str, List[str]]] = None, name: str = 'default') -> None:
        self._errors = errors or {}
        self._name = name

    def get(self, key: str, default: Any = None) -> Any:
        """Get the first error for a key."""
        errors = self._errors.get(key)
        if errors:
            return errors[0]
        return default

    def all(self, key: Optional[str] = None) -> List[str]:
        """Get all errors for a key, or all errors if no key."""
        if key is None:
            result = []
            for errors in self._errors.values():
                result.extend(errors)
            return result
        return self._errors.get(key, [])

    def has(self, key: str) -> bool:
        """Check if a key has errors."""
        return key in self._errors and len(self._errors[key]) > 0

    def first(self, key: str, format: Optional[str] = None) -> Optional[str]:
        """Get the first error for a key, optionally formatted."""
        error = self.get(key)
        if error and format:
            return format.format(error)
        return error

    def any(self) -> bool:
        """Check if there are any errors."""
        return any(len(errors) > 0 for errors in self._errors.values())

    def count(self) -> int:
        """Get total error count."""
        return sum(len(errors) for errors in self._errors.values())

    def keys(self) -> List[str]:
        """Get all keys that have errors."""
        return list(self._errors.keys())

    def to_dict(self) -> Dict[str, List[str]]:
        """Convert to dictionary."""
        return self._errors.copy()

    def __contains__(self, key: str) -> bool:
        return self.has(key)

    def __len__(self) -> int:
        return self.count()

    def __repr__(self) -> str:
        return f"ErrorBag({self._errors})"


class MessageBag:
    """
    Message bag for generic messages (not just validation errors).

    Similar to ErrorBag but for any type of messages (info, success, etc.).
    """

    def __init__(self, messages: Optional[Dict[str, List[str]]] = None) -> None:
        self._messages = messages or {}

    def add(self, key: str, message: str) -> None:
        """Add a message to a key."""
        if key not in self._messages:
            self._messages[key] = []
        self._messages[key].append(message)

    def get(self, key: str, default: Any = None) -> Any:
        """Get the first message for a key."""
        messages = self._messages.get(key)
        if messages:
            return messages[0]
        return default

    def all(self, key: Optional[str] = None) -> List[str]:
        """Get all messages for a key, or all messages if no key."""
        if key is None:
            result = []
            for messages in self._messages.values():
                result.extend(messages)
            return result
        return self._messages.get(key, [])

    def has(self, key: str) -> bool:
        """Check if a key has messages."""
        return key in self._messages and len(self._messages[key]) > 0

    def merge(self, other: 'MessageBag') -> None:
        """Merge another message bag into this one."""
        for key, messages in other._messages.items():
            for message in messages:
                self.add(key, message)

    def to_dict(self) -> Dict[str, List[str]]:
        """Convert to dictionary."""
        return self._messages.copy()

    def __contains__(self, key: str) -> bool:
        return self.has(key)

    def __len__(self) -> int:
        return sum(len(messages) for messages in self._messages.values())