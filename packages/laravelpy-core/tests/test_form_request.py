"""Tests for Form Request Validation."""

import pytest
from laravelpy_core.form_request import (
    FormRequest,
    ValidationRule,
    RequiredRule,
    StringRule,
    IntegerRule,
    EmailRule,
    MinRule,
    MaxRule,
    BetweenRule,
    InRule,
    RegexRule,
    ConfirmedRule,
    UniqueRule,
    ExistsRule,
    DateRule,
    AfterRule,
    BeforeRule,
    FileRule,
    ImageRule,
    MimesRule,
    NullableRule,
    UrlRule,
    UuidRule,
    SameRule,
    DifferentRule,
    AcceptedRule,
    RequiredIfRule,
    RequiredWithRule,
    RequiredWithoutRule,
    RequiredWithAllRule,
    RequiredWithoutAllRule,
    FileMaxRule,
    FileMinRule,
    MimetypesRule,
    DimensionsRule,
    AspectRatioRule,
    make_rule,
    ErrorBag,
    MessageBag,
    ValidationException,
)


class TestValidationRules:
    """Test individual validation rules."""

    def test_required_rule(self):
        rule = RequiredRule()
        assert rule.passes("name", "John", {}) is True
        assert rule.passes("name", "", {}) is False
        assert rule.passes("name", None, {}) is False
        assert rule.passes("name", [], {}) is False

    def test_string_rule(self):
        rule = StringRule()
        assert rule.passes("name", "John", {}) is True
        assert rule.passes("name", 123, {}) is False

    def test_integer_rule(self):
        rule = IntegerRule()
        assert rule.passes("age", 25, {}) is True
        assert rule.passes("age", "25", {}) is True
        assert rule.passes("age", "abc", {}) is False
        assert rule.passes("age", 25.5, {}) is False

    def test_email_rule(self):
        rule = EmailRule()
        assert rule.passes("email", "test@example.com", {}) is True
        assert rule.passes("email", "invalid", {}) is False
        assert rule.passes("email", 123, {}) is False

    def test_min_rule(self):
        rule = MinRule(5)
        assert rule.passes("name", "Johnny", {}) is True
        assert rule.passes("name", "John", {}) is False
        assert rule.passes("age", 10, {}) is True
        assert rule.passes("age", 3, {}) is False
        assert rule.passes("items", [1, 2, 3, 4, 5], {}) is True
        assert rule.passes("items", [1, 2], {}) is False

    def test_max_rule(self):
        rule = MaxRule(10)
        assert rule.passes("name", "Johnny", {}) is True
        assert rule.passes("name", "Johnny Appleseed", {}) is False
        assert rule.passes("age", 5, {}) is True
        assert rule.passes("age", 15, {}) is False

    def test_between_rule(self):
        rule = BetweenRule(5, 10)
        assert rule.passes("name", "Johnny", {}) is True
        assert rule.passes("name", "John", {}) is False
        assert rule.passes("name", "Johnny Appleseed", {}) is False
        assert rule.passes("age", 7, {}) is True
        assert rule.passes("age", 3, {}) is False

    def test_in_rule(self):
        rule = InRule(["foo", "bar", "baz"])
        assert rule.passes("status", "foo", {}) is True
        assert rule.passes("status", "invalid", {}) is False

    def test_regex_rule(self):
        rule = RegexRule(r"^[a-z]+$")
        assert rule.passes("name", "john", {}) is True
        assert rule.passes("name", "John123", {}) is False

    def test_confirmed_rule(self):
        rule = ConfirmedRule()
        assert rule.passes("password", "secret", {"password_confirmation": "secret"}) is True
        assert rule.passes("password", "secret", {"password_confirmation": "different"}) is False

    def test_date_rule(self):
        rule = DateRule()
        assert rule.passes("date", "2024-01-15", {}) is True
        assert rule.passes("date", "invalid", {}) is False

    def test_after_rule(self):
        rule = AfterRule("2024-01-01")
        assert rule.passes("date", "2024-06-15", {}) is True
        assert rule.passes("date", "2023-12-31", {}) is False

    def test_before_rule(self):
        rule = BeforeRule("2024-12-31")
        assert rule.passes("date", "2024-06-15", {}) is True
        assert rule.passes("date", "2025-01-01", {}) is False

    def test_nullable_rule(self):
        rule = NullableRule()
        assert rule.passes("name", None, {}) is True
        assert rule.passes("name", "", {}) is True
        assert rule.passes("name", "John", {}) is False

    def test_url_rule(self):
        rule = UrlRule()
        assert rule.passes("url", "https://example.com", {}) is True
        assert rule.passes("url", "http://example.com", {}) is True
        assert rule.passes("url", "ftp://example.com", {}) is True
        assert rule.passes("url", "invalid", {}) is False
        assert rule.passes("url", 123, {}) is False

    def test_uuid_rule(self):
        rule = UuidRule()
        assert rule.passes("id", "123e4567-e89b-12d3-a456-426614174000", {}) is True
        assert rule.passes("id", "123E4567-E89B-12D3-A456-426614174000", {}) is True
        assert rule.passes("id", "invalid", {}) is False
        assert rule.passes("id", "123", {}) is False

    def test_same_rule(self):
        rule = SameRule("email")
        assert rule.passes("email_confirmation", "test@example.com", {"email": "test@example.com"}) is True
        assert rule.passes("email_confirmation", "different@example.com", {"email": "test@example.com"}) is False

    def test_different_rule(self):
        rule = DifferentRule("old_password")
        assert rule.passes("new_password", "new123", {"old_password": "old123"}) is True
        assert rule.passes("new_password", "old123", {"old_password": "old123"}) is False

    def test_accepted_rule(self):
        rule = AcceptedRule()
        assert rule.passes("terms", True, {}) is True
        assert rule.passes("terms", 1, {}) is True
        assert rule.passes("terms", "1", {}) is True
        assert rule.passes("terms", "true", {}) is True
        assert rule.passes("terms", "on", {}) is True
        assert rule.passes("terms", "yes", {}) is True
        assert rule.passes("terms", False, {}) is False
        assert rule.passes("terms", 0, {}) is False
        assert rule.passes("terms", "no", {}) is False

    def test_required_if_rule(self):
        rule = RequiredIfRule("account_type", "premium")
        # Required when account_type is premium
        assert rule.passes("credit_card", "1234", {"account_type": "premium"}) is True
        assert rule.passes("credit_card", "", {"account_type": "premium"}) is False
        assert rule.passes("credit_card", None, {"account_type": "premium"}) is False
        # Not required when account_type is not premium
        assert rule.passes("credit_card", "", {"account_type": "free"}) is True
        assert rule.passes("credit_card", None, {"account_type": "free"}) is True

    def test_required_if_multiple_values(self):
        rule = RequiredIfRule("status", "pending", "approved")
        assert rule.passes("notes", "some notes", {"status": "pending"}) is True
        assert rule.passes("notes", "some notes", {"status": "approved"}) is True
        assert rule.passes("notes", "", {"status": "pending"}) is False
        assert rule.passes("notes", "", {"status": "rejected"}) is True

    def test_required_with_rule(self):
        rule = RequiredWithRule("phone", "email")
        # Required if phone OR email is present
        assert rule.passes("address", "123 Main St", {"phone": "555-1234"}) is True
        assert rule.passes("address", "123 Main St", {"email": "test@example.com"}) is True
        assert rule.passes("address", "", {"phone": "555-1234"}) is False
        # Not required if neither is present
        assert rule.passes("address", "", {"phone": ""}) is True
        assert rule.passes("address", None, {}) is True

    def test_required_without_rule(self):
        rule = RequiredWithoutRule("phone", "email")
        # Required if phone OR email is missing
        assert rule.passes("address", "123 Main St", {"phone": ""}) is True
        assert rule.passes("address", "123 Main St", {"email": ""}) is True
        assert rule.passes("address", "", {"phone": ""}) is False
        # Not required if both are present
        assert rule.passes("address", "", {"phone": "555-1234", "email": "test@example.com"}) is True

    def test_required_with_all_rule(self):
        rule = RequiredWithAllRule("first_name", "last_name")
        # Required if BOTH first_name AND last_name are present
        assert rule.passes("middle_name", "X", {"first_name": "John", "last_name": "Doe"}) is True
        assert rule.passes("middle_name", "", {"first_name": "John", "last_name": "Doe"}) is False
        # Not required if either is missing
        assert rule.passes("middle_name", "", {"first_name": "John"}) is True
        assert rule.passes("middle_name", "", {}) is True

    def test_required_without_all_rule(self):
        rule = RequiredWithoutAllRule("first_name", "last_name")
        # Required if BOTH first_name AND last_name are missing
        assert rule.passes("email", "test@example.com", {}) is True
        assert rule.passes("email", "", {}) is False
        # Not required if either is present
        assert rule.passes("email", "", {"first_name": "John"}) is True
        assert rule.passes("email", "", {"last_name": "Doe"}) is True

    def test_file_max_rule(self):
        rule = FileMaxRule(100)  # 100 KB
        # Mock file with size
        class MockFile:
            def __init__(self, size):
                self.size = size
        small_file = MockFile(50 * 1024)
        large_file = MockFile(200 * 1024)
        assert rule.passes("avatar", small_file, {}) is True
        assert rule.passes("avatar", large_file, {}) is False

    def test_file_min_rule(self):
        rule = FileMinRule(50)  # 50 KB
        class MockFile:
            def __init__(self, size):
                self.size = size
        small_file = MockFile(10 * 1024)
        large_file = MockFile(100 * 1024)
        assert rule.passes("avatar", small_file, {}) is False
        assert rule.passes("avatar", large_file, {}) is True

    def test_mimetypes_rule(self):
        rule = MimetypesRule(["image/jpeg", "image/png"])
        class MockFile:
            def __init__(self, filename):
                self.filename = filename
        jpeg_file = MockFile("test.jpg")
        png_file = MockFile("test.png")
        pdf_file = MockFile("test.pdf")
        assert rule.passes("avatar", jpeg_file, {}) is True
        assert rule.passes("avatar", png_file, {}) is True
        assert rule.passes("avatar", pdf_file, {}) is False

    def test_dimensions_rule(self):
        rule = DimensionsRule(min_width=100, max_width=1000, min_height=100, max_height=1000)
        class MockFile:
            def __init__(self, filename):
                self.filename = filename
        image_file = MockFile("test.jpg")
        assert rule.passes("avatar", image_file, {}) is True

    def test_aspect_ratio_rule(self):
        rule = AspectRatioRule("16/9")
        class MockFile:
            def __init__(self, filename):
                self.filename = filename
        image_file = MockFile("test.jpg")
        assert rule.passes("avatar", image_file, {}) is True


class TestMakeRule:
    """Test the make_rule factory function."""

    def test_make_required(self):
        rule = make_rule("required")
        assert isinstance(rule, RequiredRule)

    def test_make_string(self):
        rule = make_rule("string")
        assert isinstance(rule, StringRule)

    def test_make_integer(self):
        rule = make_rule("integer")
        assert isinstance(rule, IntegerRule)

    def test_make_email(self):
        rule = make_rule("email")
        assert isinstance(rule, EmailRule)

    def test_make_min(self):
        rule = make_rule("min:5")
        assert isinstance(rule, MinRule)
        assert rule.min_value == 5

    def test_make_max(self):
        rule = make_rule("max:10")
        assert isinstance(rule, MaxRule)
        assert rule.max_value == 10

    def test_make_between(self):
        rule = make_rule("between:5,10")
        assert isinstance(rule, BetweenRule)
        assert rule.min_value == 5
        assert rule.max_value == 10

    def test_make_in(self):
        rule = make_rule("in:foo,bar,baz")
        assert isinstance(rule, InRule)
        assert rule.values == ["foo", "bar", "baz"]

    def test_make_regex(self):
        rule = make_rule("regex:^[a-z]+$")
        assert isinstance(rule, RegexRule)
        assert rule.pattern == "^[a-z]+$"

    def test_make_confirmed(self):
        rule = make_rule("confirmed")
        assert isinstance(rule, ConfirmedRule)

    def test_make_unique(self):
        rule = make_rule("unique:users,email")
        assert isinstance(rule, UniqueRule)
        assert rule.table == "users"
        assert rule.column == "email"

    def test_make_exists(self):
        rule = make_rule("exists:users,id")
        assert isinstance(rule, ExistsRule)
        assert rule.table == "users"
        assert rule.column == "id"

    def test_make_date(self):
        rule = make_rule("date")
        assert isinstance(rule, DateRule)

    def test_make_after(self):
        rule = make_rule("after:2024-01-01")
        assert isinstance(rule, AfterRule)
        assert rule.date == "2024-01-01"

    def test_make_before(self):
        rule = make_rule("before:2024-12-31")
        assert isinstance(rule, BeforeRule)
        assert rule.date == "2024-12-31"

    def test_make_file(self):
        rule = make_rule("file")
        assert isinstance(rule, FileRule)

    def test_make_image(self):
        rule = make_rule("image")
        assert isinstance(rule, ImageRule)

    def test_make_mimes(self):
        rule = make_rule("mimes:jpg,png")
        assert isinstance(rule, MimesRule)
        assert rule.mimes == ["jpg", "png"]

    def test_make_nullable(self):
        rule = make_rule("nullable")
        assert isinstance(rule, NullableRule)

    def test_make_url(self):
        rule = make_rule("url")
        assert isinstance(rule, UrlRule)

    def test_make_uuid(self):
        rule = make_rule("uuid")
        assert isinstance(rule, UuidRule)

    def test_make_same(self):
        rule = make_rule("same:email")
        assert isinstance(rule, SameRule)
        assert rule.other_field == "email"

    def test_make_different(self):
        rule = make_rule("different:old_password")
        assert isinstance(rule, DifferentRule)
        assert rule.other_field == "old_password"

    def test_make_accepted(self):
        rule = make_rule("accepted")
        assert isinstance(rule, AcceptedRule)

    def test_make_required_if(self):
        rule = make_rule("required_if:account_type,premium")
        assert isinstance(rule, RequiredIfRule)
        assert rule.other_field == "account_type"
        assert rule.values == ("premium",)

    def test_make_required_if_multiple(self):
        rule = make_rule("required_if:status,pending,approved")
        assert isinstance(rule, RequiredIfRule)
        assert rule.other_field == "status"
        assert rule.values == ("pending", "approved")

    def test_make_required_with(self):
        rule = make_rule("required_with:phone,email")
        assert isinstance(rule, RequiredWithRule)
        assert rule.other_fields == ("phone", "email")

    def test_make_required_without(self):
        rule = make_rule("required_without:phone,email")
        assert isinstance(rule, RequiredWithoutRule)
        assert rule.other_fields == ("phone", "email")

    def test_make_required_with_all(self):
        rule = make_rule("required_with_all:first_name,last_name")
        assert isinstance(rule, RequiredWithAllRule)
        assert rule.other_fields == ("first_name", "last_name")

    def test_make_required_without_all(self):
        rule = make_rule("required_without_all:first_name,last_name")
        assert isinstance(rule, RequiredWithoutAllRule)
        assert rule.other_fields == ("first_name", "last_name")

    def test_make_mimetypes(self):
        rule = make_rule("mimetypes:image/jpeg,image/png")
        assert isinstance(rule, MimetypesRule)
        assert rule.mimetypes == ["image/jpeg", "image/png"]

    def test_make_dimensions(self):
        rule = make_rule("dimensions:min_width=100,max_width=1000,min_height=100,max_height=1000")
        assert isinstance(rule, DimensionsRule)
        assert rule.min_width == 100
        assert rule.max_width == 1000
        assert rule.min_height == 100
        assert rule.max_height == 1000

    def test_make_dimensions_with_ratio(self):
        rule = make_rule("dimensions:ratio=16/9")
        assert isinstance(rule, DimensionsRule)
        assert rule.ratio == "16/9"

    def test_make_aspect_ratio(self):
        rule = make_rule("aspect_ratio:16/9")
        assert isinstance(rule, AspectRatioRule)
        assert rule.ratio == "16/9"

    def test_unknown_rule(self):
        with pytest.raises(ValueError):
            make_rule("unknown_rule")

    def test_pipe_separated_rules(self):
        # Test that pipe separation works in _build_rules
        class TestFormRequest(FormRequest):
            def rules(self):
                return {"email": "required|email|max:255"}

        form = TestFormRequest()
        form.set_request(type('obj', (object,), {'input': lambda self: {'email': 'test@example.com'}})())
        form.validate()
        assert form.validated() == {'email': 'test@example.com'}


class TestFormRequest:
    """Test FormRequest class."""

    def test_basic_validation(self):
        class UserFormRequest(FormRequest):
            def rules(self):
                return {
                    "name": "required|string|min:2|max:50",
                    "email": "required|email",
                    "age": "integer|min:18|max:100",
                }

        class MockRequest:
            def input(self):
                return {
                    "name": "John Doe",
                    "email": "john@example.com",
                    "age": 30,
                }

        form = UserFormRequest()
        form.set_request(MockRequest())
        validated = form.validate()
        assert validated["name"] == "John Doe"
        assert validated["email"] == "john@example.com"
        assert validated["age"] == 30

    def test_validation_failure(self):
        class UserFormRequest(FormRequest):
            def rules(self):
                return {
                    "name": "required|string",
                    "email": "required|email",
                }

        class MockRequest:
            def input(self):
                return {
                    "name": "",
                    "email": "invalid",
                }

        form = UserFormRequest()
        form.set_request(MockRequest())
        with pytest.raises(ValidationException) as exc_info:
            form.validate()
        assert "name" in exc_info.value.errors
        assert "email" in exc_info.value.errors

    def test_custom_messages(self):
        class UserFormRequest(FormRequest):
            def rules(self):
                return {"name": "required"}

            def messages(self):
                return {"name.required": "Custom name required message"}

        class MockRequest:
            def input(self):
                return {"name": ""}

        form = UserFormRequest()
        form.set_request(MockRequest())
        with pytest.raises(ValidationException) as exc_info:
            form.validate()
        assert "Custom name required message" in exc_info.value.errors["name"][0]

    def test_custom_attributes(self):
        class UserFormRequest(FormRequest):
            def rules(self):
                return {"email": "required|email"}

            def attributes(self):
                return {"email": "email address"}

        class MockRequest:
            def input(self):
                return {"email": "invalid"}

        form = UserFormRequest()
        form.set_request(MockRequest())
        with pytest.raises(ValidationException) as exc_info:
            form.validate()
        assert "email address" in exc_info.value.errors["email"][0]

    def test_validated_method(self):
        class UserFormRequest(FormRequest):
            def rules(self):
                return {"name": "required", "email": "required|email"}

        class MockRequest:
            def input(self):
                return {"name": "John", "email": "john@example.com", "extra": "ignored"}

        form = UserFormRequest()
        form.set_request(MockRequest())
        form.validate()
        assert form.validated() == {"name": "John", "email": "john@example.com"}
        assert form.validated("name") == "John"
        assert form.validated("email") == "john@example.com"
        assert form.validated("nonexistent", "default") == "default"

    def test_safe_method(self):
        class UserFormRequest(FormRequest):
            def rules(self):
                return {"name": "required", "email": "required|email", "password": "required"}

        class MockRequest:
            def input(self):
                return {"name": "John", "email": "john@example.com", "password": "secret"}

        form = UserFormRequest()
        form.set_request(MockRequest())
        form.validate()
        safe = form.safe(["name", "email"])
        assert safe == {"name": "John", "email": "john@example.com"}
        assert "password" not in safe

    def test_nested_validation(self):
        class UserFormRequest(FormRequest):
            def rules(self):
                return {"user.name": "required|string", "user.email": "required|email"}

        class MockRequest:
            def input(self):
                return {"user": {"name": "John", "email": "john@example.com"}}

        form = UserFormRequest()
        form.set_request(MockRequest())
        validated = form.validate()
        assert validated["user"]["name"] == "John"
        assert validated["user"]["email"] == "john@example.com"

    def test_nested_validation_failure(self):
        class UserFormRequest(FormRequest):
            def rules(self):
                return {"user.name": "required", "user.email": "required|email"}

        class MockRequest:
            def input(self):
                return {"user": {"name": "", "email": "invalid"}}

        form = UserFormRequest()
        form.set_request(MockRequest())
        with pytest.raises(ValidationException) as exc_info:
            form.validate()
        assert "user.name" in exc_info.value.errors
        assert "user.email" in exc_info.value.errors

    def test_validated_with_dot_notation(self):
        class UserFormRequest(FormRequest):
            def rules(self):
                return {"user.profile.name": "required"}

        class MockRequest:
            def input(self):
                return {"user": {"profile": {"name": "John"}}}

        form = UserFormRequest()
        form.set_request(MockRequest())
        form.validate()
        assert form.validated("user.profile.name") == "John"
        assert form.validated("user.profile.missing", "default") == "default"

    def test_errors_method(self):
        class UserFormRequest(FormRequest):
            def rules(self):
                return {"name": "required"}

        class MockRequest:
            def input(self):
                return {"name": ""}

        form = UserFormRequest()
        form.set_request(MockRequest())
        try:
            form.validate()
        except ValidationException:
            pass
        errors = form.errors()
        assert "name" in errors
        assert len(errors["name"]) > 0

    def test_failed_method(self):
        class UserFormRequest(FormRequest):
            def rules(self):
                return {"name": "required"}

        class MockRequest:
            def input(self):
                return {"name": "John"}

        form = UserFormRequest()
        form.set_request(MockRequest())
        form.validate()
        assert form.failed() is False

        class MockRequest2:
            def input(self):
                return {"name": ""}

        form2 = UserFormRequest()
        form2.set_request(MockRequest2())
        try:
            form2.validate()
        except ValidationException:
            pass
        assert form2.failed() is True


class TestErrorBag:
    """Test ErrorBag class."""

    def test_error_bag_basic(self):
        bag = ErrorBag({"name": ["Required", "Too short"], "email": ["Invalid"]})
        assert bag.get("name") == "Required"
        assert bag.all("name") == ["Required", "Too short"]
        assert bag.all() == ["Required", "Too short", "Invalid"]
        assert bag.has("name") is True
        assert bag.has("missing") is False
        assert bag.first("name") == "Required"
        assert bag.first("name", ":message") == ":message"
        assert bag.any() is True
        assert bag.count() == 3
        assert bag.keys() == ["name", "email"]
        assert "name" in bag
        assert "missing" not in bag
        assert len(bag) == 3

    def test_error_bag_empty(self):
        bag = ErrorBag({})
        assert bag.any() is False
        assert bag.count() == 0
        assert bag.get("name") is None


class TestMessageBag:
    """Test MessageBag class."""

    def test_message_bag_basic(self):
        bag = MessageBag()
        bag.add("info", "Message 1")
        bag.add("info", "Message 2")
        bag.add("success", "Done")
        assert bag.get("info") == "Message 1"
        assert bag.all("info") == ["Message 1", "Message 2"]
        assert bag.all() == ["Message 1", "Message 2", "Done"]
        assert bag.has("info") is True
        assert bag.has("missing") is False

    def test_message_bag_merge(self):
        bag1 = MessageBag({"info": ["Message 1"]})
        bag2 = MessageBag({"success": ["Done"], "info": ["Message 2"]})
        bag1.merge(bag2)
        assert bag1.all("info") == ["Message 1", "Message 2"]
        assert bag1.all("success") == ["Done"]


class TestValidatesRequests:
    """Test ValidatesRequests trait."""

    def test_validate_inline(self):
        class TestController:
            def validate(self, request, rules, messages=None, attributes=None):
                from laravelpy_core.form_request import ValidatesRequests
                return ValidatesRequests().validate(request, rules, messages, attributes)

        class MockRequest:
            def input(self):
                return {"email": "test@example.com"}

        controller = TestController()
        validated = controller.validate(MockRequest(), {"email": "required|email"})
        assert validated["email"] == "test@example.com"

    def test_validate_inline_failure(self):
        class TestController:
            def validate(self, request, rules, messages=None, attributes=None):
                from laravelpy_core.form_request import ValidatesRequests
                return ValidatesRequests().validate(request, rules, messages, attributes)

        class MockRequest:
            def input(self):
                return {"email": "invalid"}

        controller = TestController()
        with pytest.raises(ValidationException):
            controller.validate(MockRequest(), {"email": "required|email"})


if __name__ == "__main__":
    pytest.main([__file__, "-v"])