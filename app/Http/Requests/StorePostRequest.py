"""Form request for StorePostRequest."""

from laravelpy_core import FormRequest


class StorePostRequest(FormRequest):
    """StorePostRequest form request."""

    def authorize(self) -> bool:
        """Determine if the user is authorized to make this request."""
        return True

    def rules(self) -> dict:
        """Get the validation rules that apply to the request."""
        return {
            # "field": "required|string|max:255",
        }
