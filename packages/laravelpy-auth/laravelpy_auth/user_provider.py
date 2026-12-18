"""LaravelPy User Provider."""

from __future__ import annotations

from typing import Any, Optional, Dict, List


class UserProvider:
    """
    LaravelPy User Provider.

    Responsible for loading users from the underlying user storage.
    """

    def retrieve_by_id(self, id: int) -> Optional[Any]:
        """
        Retrieve a user by their primary key.

        :param id: The user's primary key
        :return: User data or None
        """
        # In a real implementation, this would query the database
        # For now, return simplified user data
        return {"id": id, "email": f"user-{id}@example.com", "name": f"User {id}"}

    def retrieve_by_credentials(self, credentials: Dict[str, str]) -> Optional[Any]:
        """
        Retrieve a user by credentials (e.g., for authentication).

        :param credentials: A dictionary of credentials (e.g., {'email': 'value', 'password': 'value'})
        :return: User data or None
        """
        # In a real implementation, this would verify credentials against the database
        # For now, return a user if credentials are provided
        email = credentials.get("email", "")
        if email:
            # Simplified: return user if email format looks valid
            import re
            if re.match(r"[^@]+@[^@]+\.[^@]+", email):
                return {"id": 1, "email": email, "name": "Test User"}
        return None

    def retrieve_by_token(self, token: str) -> Optional[Any]:
        """
        Retrieve a user by token (for token authentication).

        :param token: The authentication token
        :return: User data or None
        """
        # In a real implementation, this would look up the token in the database
        # For now, return user data
        return {"id": 1, "email": f"token-user-{token[:8]}@example.com", "name": "Token User"}


# Convenience function
def user_provider() -> UserProvider:
    """Create a new UserProvider instance."""
    return UserProvider()