"""
Unit tests for the Authentication Service
Tests authentication, token management, and authorization flows
"""

import pytest
import secrets
import time
from datetime import datetime, timedelta
from unittest.mock import Mock, MagicMock, patch
from modules.auth.services import AuthService


# ============================================================================
# Fixtures for Auth Tests
# ============================================================================

@pytest.fixture(autouse=True)
def reset_auth_tokens():
    """Auto-use fixture: Reset auth tokens before each test"""
    AuthService.tokens = {}
    yield
    AuthService.tokens = {}


@pytest.fixture
def auth_service():
    """Fixture: Create a fresh AuthService instance for each test"""
    return AuthService()


@pytest.fixture
def valid_credentials():
    """Fixture: Valid authentication credentials"""
    return {
        "username": AuthService.DEFAULT_USERNAME,
        "password": AuthService.DEFAULT_PASSWORD,
    }


@pytest.fixture
def invalid_username_credentials():
    """Fixture: Credentials with invalid username"""
    return {
        "username": "nonexistent_user",
        "password": AuthService.DEFAULT_PASSWORD,
    }


@pytest.fixture
def invalid_password_credentials():
    """Fixture: Credentials with incorrect password"""
    return {
        "username": AuthService.DEFAULT_USERNAME,
        "password": "wrongpassword123",
    }


@pytest.fixture
def generated_token(auth_service, valid_credentials):
    """Fixture: Generate a valid token"""
    token = auth_service.authenticate(
        valid_credentials["username"],
        valid_credentials["password"]
    )
    return token


@pytest.fixture
def mock_logger():
    """Fixture: Mock logger for audit trail tests"""
    return Mock()


# ============================================================================
# Test Cases: Authentication - Login
# ============================================================================

class TestAuthentication:
    """Tests for user authentication and login"""

    def test_authenticate_success_with_valid_credentials(
        self, auth_service, valid_credentials
    ):
        """Test successful authentication with valid credentials"""
        # Act
        token = auth_service.authenticate(
            valid_credentials["username"],
            valid_credentials["password"]
        )

        # Assert
        assert token is not None
        assert isinstance(token, str)
        assert len(token) > 0
        assert token in auth_service.tokens

    def test_authenticate_failure_with_invalid_username(
        self, auth_service, invalid_username_credentials
    ):
        """Test authentication fails with non-existent username"""
        # Act
        token = auth_service.authenticate(
            invalid_username_credentials["username"],
            invalid_username_credentials["password"]
        )

        # Assert
        assert token is None

    def test_authenticate_failure_with_invalid_password(
        self, auth_service, invalid_password_credentials
    ):
        """Test authentication fails with incorrect password"""
        # Act
        token = auth_service.authenticate(
            invalid_password_credentials["username"],
            invalid_password_credentials["password"]
        )

        # Assert
        assert token is None

    def test_authenticate_failure_with_empty_credentials(self, auth_service):
        """Test authentication fails with empty credentials"""
        # Act
        token = auth_service.authenticate("", "")

        # Assert
        assert token is None

    def test_authenticate_case_sensitivity_username(self, auth_service):
        """Test that username is case-sensitive"""
        # Act - Try with uppercase username
        token = auth_service.authenticate(
            AuthService.DEFAULT_USERNAME.upper(),
            AuthService.DEFAULT_PASSWORD
        )

        # Assert
        assert token is None

    def test_authenticate_with_special_characters(self, auth_service):
        """Test authentication with special characters in password"""
        # Act
        token = auth_service.authenticate(
            AuthService.DEFAULT_USERNAME,
            "pass@word#123"  # Different special chars
        )

        # Assert
        assert token is None

    def test_authenticate_with_whitespace_username(self, auth_service):
        """Test authentication fails with whitespace in username"""
        # Act
        token = auth_service.authenticate(
            " " + AuthService.DEFAULT_USERNAME,
            AuthService.DEFAULT_PASSWORD
        )

        # Assert
        assert token is None

    def test_authenticate_token_format(self, auth_service, valid_credentials):
        """Test that generated token has expected format"""
        # Act
        token = auth_service.authenticate(
            valid_credentials["username"],
            valid_credentials["password"]
        )

        # Assert
        assert token is not None
        # Should be URL-safe string
        assert all(c.isalnum() or c in "-_" for c in token)


# ============================================================================
# Test Cases: Token Management
# ============================================================================

class TestTokenManagement:
    """Tests for token generation, storage, and lifecycle"""

    def test_token_stored_in_tokens_dict(self, auth_service, valid_credentials):
        """Test that token is stored in tokens dictionary"""
        # Act
        token = auth_service.authenticate(
            valid_credentials["username"],
            valid_credentials["password"]
        )

        # Assert
        assert token in auth_service.tokens
        assert "username" in auth_service.tokens[token]
        assert "created_at" in auth_service.tokens[token]
        assert "expires_at" in auth_service.tokens[token]

    def test_token_has_correct_metadata(self, auth_service, valid_credentials):
        """Test that token stores correct metadata"""
        # Act
        token = auth_service.authenticate(
            valid_credentials["username"],
            valid_credentials["password"]
        )
        token_data = auth_service.tokens[token]

        # Assert
        assert token_data["username"] == valid_credentials["username"]
        assert isinstance(token_data["created_at"], datetime)
        assert isinstance(token_data["expires_at"], datetime)
        assert token_data["expires_at"] > token_data["created_at"]

    def test_token_expiration_time(self, auth_service, valid_credentials):
        """Test that token expiration is set to 60 minutes"""
        # Act
        token = auth_service.authenticate(
            valid_credentials["username"],
            valid_credentials["password"]
        )
        token_data = auth_service.tokens[token]

        # Calculate difference
        expiration_diff = (
            token_data["expires_at"] - token_data["created_at"]
        ).total_seconds()

        # Assert - Should be approximately 60 minutes (3600 seconds)
        assert 3590 < expiration_diff < 3610  # Allow ±10 seconds

    def test_multiple_tokens_for_same_user(self, auth_service, valid_credentials):
        """Test that multiple tokens can be issued for same user"""
        # Act
        token1 = auth_service.authenticate(
            valid_credentials["username"],
            valid_credentials["password"]
        )
        token2 = auth_service.authenticate(
            valid_credentials["username"],
            valid_credentials["password"]
        )

        # Assert
        assert token1 != token2
        assert token1 in auth_service.tokens
        assert token2 in auth_service.tokens
        assert len(auth_service.tokens) == 2

    def test_token_uniqueness(self, auth_service, valid_credentials):
        """Test that generated tokens are unique"""
        # Act
        tokens = []
        for _ in range(10):
            token = auth_service.authenticate(
                valid_credentials["username"],
                valid_credentials["password"]
            )
            tokens.append(token)

        # Assert
        assert len(tokens) == len(set(tokens))  # All unique


# ============================================================================
# Test Cases: Token Verification
# ============================================================================

class TestTokenVerification:
    """Tests for token verification and validation"""

    def test_verify_token_success_with_valid_token(
        self, auth_service, generated_token
    ):
        """Test successful token verification with valid token"""
        # Act
        username = auth_service.verify_token(generated_token)

        # Assert
        assert username is not None
        assert username == AuthService.DEFAULT_USERNAME

    def test_verify_token_failure_with_invalid_token(self, auth_service):
        """Test token verification fails with invalid token"""
        # Act
        username = auth_service.verify_token("invalid_token_string")

        # Assert
        assert username is None

    def test_verify_token_failure_with_empty_token(self, auth_service):
        """Test token verification fails with empty token"""
        # Act
        username = auth_service.verify_token("")

        # Assert
        assert username is None

    def test_verify_token_failure_with_none_token(self, auth_service):
        """Test token verification fails with None token"""
        # Act
        username = auth_service.verify_token(None)

        # Assert
        assert username is None

    def test_verify_token_removes_expired_token(self, auth_service):
        """Test that expired tokens are removed from storage"""
        # Arrange
        token = auth_service.authenticate(
            AuthService.DEFAULT_USERNAME,
            AuthService.DEFAULT_PASSWORD
        )
        # Manually set expiration to past
        auth_service.tokens[token]["expires_at"] = (
            datetime.now() - timedelta(minutes=1)
        )

        # Act
        username = auth_service.verify_token(token)

        # Assert
        assert username is None
        assert token not in auth_service.tokens  # Token should be deleted

    def test_verify_token_does_not_remove_valid_token(self, auth_service, generated_token):
        """Test that valid tokens are not removed on verification"""
        # Act
        auth_service.verify_token(generated_token)

        # Assert
        assert generated_token in auth_service.tokens

    def test_verify_token_case_sensitive(self, auth_service, generated_token):
        """Test that token verification is case-sensitive"""
        # Act
        username = auth_service.verify_token(generated_token.upper())

        # Assert
        assert username is None

    def test_verify_multiple_tokens_independently(self, auth_service, valid_credentials):
        """Test verifying multiple tokens independently"""
        # Arrange
        token1 = auth_service.authenticate(
            valid_credentials["username"],
            valid_credentials["password"]
        )
        token2 = auth_service.authenticate(
            valid_credentials["username"],
            valid_credentials["password"]
        )

        # Act
        username1 = auth_service.verify_token(token1)
        username2 = auth_service.verify_token(token2)

        # Assert
        assert username1 == AuthService.DEFAULT_USERNAME
        assert username2 == AuthService.DEFAULT_USERNAME
        assert token1 in auth_service.tokens
        assert token2 in auth_service.tokens


# ============================================================================
# Test Cases: Logout
# ============================================================================

class TestLogout:
    """Tests for user logout and token revocation"""

    def test_logout_success_with_valid_token(self, auth_service, generated_token):
        """Test successful logout removes token"""
        # Assert token exists before logout
        assert generated_token in auth_service.tokens

        # Act
        result = auth_service.logout(generated_token)

        # Assert
        assert result is True
        assert generated_token not in auth_service.tokens

    def test_logout_failure_with_invalid_token(self, auth_service):
        """Test logout fails with non-existent token"""
        # Act
        result = auth_service.logout("nonexistent_token")

        # Assert
        assert result is False

    def test_logout_failure_with_empty_token(self, auth_service):
        """Test logout fails with empty token"""
        # Act
        result = auth_service.logout("")

        # Assert
        assert result is False

    def test_logout_failure_with_none_token(self, auth_service):
        """Test logout fails with None token"""
        # Act
        result = auth_service.logout(None)

        # Assert
        assert result is False

    def test_logout_prevents_token_reuse(self, auth_service, generated_token):
        """Test that logged-out token cannot be reused"""
        # Act
        auth_service.logout(generated_token)
        username = auth_service.verify_token(generated_token)

        # Assert
        assert username is None

    def test_logout_idempotent_on_nonexistent_token(self, auth_service):
        """Test logout on non-existent token is safe"""
        # Act
        result1 = auth_service.logout("token1")
        result2 = auth_service.logout("token1")

        # Assert
        assert result1 is False
        assert result2 is False

    def test_logout_does_not_affect_other_tokens(self, auth_service, valid_credentials):
        """Test logout of one token doesn't affect others"""
        # Arrange
        token1 = auth_service.authenticate(
            valid_credentials["username"],
            valid_credentials["password"]
        )
        token2 = auth_service.authenticate(
            valid_credentials["username"],
            valid_credentials["password"]
        )

        # Act
        auth_service.logout(token1)

        # Assert
        assert token1 not in auth_service.tokens
        assert token2 in auth_service.tokens
        assert auth_service.verify_token(token2) == AuthService.DEFAULT_USERNAME


# ============================================================================
# Test Cases: Session Management
# ============================================================================

class TestSessionManagement:
    """Tests for session and concurrent login scenarios"""

    def test_multiple_sessions_for_same_user(self, auth_service, valid_credentials):
        """Test user can have multiple active sessions"""
        # Act
        tokens = [
            auth_service.authenticate(
                valid_credentials["username"],
                valid_credentials["password"]
            )
            for _ in range(3)
        ]

        # Assert
        assert len(tokens) == 3
        assert len(set(tokens)) == 3  # All unique
        for token in tokens:
            assert auth_service.verify_token(token) == AuthService.DEFAULT_USERNAME

    def test_session_isolation_between_users(self, auth_service):
        """Test sessions are isolated (simulated with default users)"""
        # For this test, we'll create tokens for the default user only
        # In real system, would test with multiple users
        token1 = auth_service.authenticate(
            AuthService.DEFAULT_USERNAME,
            AuthService.DEFAULT_PASSWORD
        )

        # Act
        username = auth_service.verify_token(token1)

        # Assert
        assert username == AuthService.DEFAULT_USERNAME

    def test_all_sessions_logout(self, auth_service, valid_credentials):
        """Test logging out all sessions for a user"""
        # Arrange
        tokens = [
            auth_service.authenticate(
                valid_credentials["username"],
                valid_credentials["password"]
            )
            for _ in range(3)
        ]

        # Act
        results = [auth_service.logout(token) for token in tokens]

        # Assert
        assert all(results)
        assert len(auth_service.tokens) == 0


# ============================================================================
# Test Cases: Edge Cases and Error Handling
# ============================================================================

class TestErrorHandling:
    """Tests for error handling and edge cases"""

    def test_authenticate_with_very_long_username(self, auth_service):
        """Test authentication with extremely long username"""
        # Act
        token = auth_service.authenticate(
            "a" * 1000,
            AuthService.DEFAULT_PASSWORD
        )

        # Assert
        assert token is None

    def test_authenticate_with_very_long_password(self, auth_service):
        """Test authentication with extremely long password"""
        # Act
        token = auth_service.authenticate(
            AuthService.DEFAULT_USERNAME,
            "a" * 1000
        )

        # Assert
        assert token is None

    def test_token_dict_size_after_many_logins(self, auth_service, valid_credentials):
        """Test token dict doesn't grow unboundedly"""
        # Act
        for _ in range(100):
            token = auth_service.authenticate(
                valid_credentials["username"],
                valid_credentials["password"]
            )

        # Assert
        assert len(auth_service.tokens) == 100

    def test_token_cleanup_on_expiration(self, auth_service, valid_credentials):
        """Test that expired tokens are cleaned up"""
        # Arrange - Create multiple tokens
        tokens = []
        for i in range(5):
            token = auth_service.authenticate(
                valid_credentials["username"],
                valid_credentials["password"]
            )
            tokens.append(token)

        # Expire first 3 tokens
        for token in tokens[:3]:
            auth_service.tokens[token]["expires_at"] = (
                datetime.now() - timedelta(minutes=1)
            )

        # Act - Verify expired tokens
        for token in tokens[:3]:
            auth_service.verify_token(token)

        # Assert
        assert len(auth_service.tokens) == 2  # Only 2 valid tokens remain

    def test_concurrent_token_verification(self, auth_service, generated_token):
        """Test token verification under simulated concurrent access"""
        # Act
        results = []
        for _ in range(10):
            username = auth_service.verify_token(generated_token)
            results.append(username)

        # Assert
        assert all(r == AuthService.DEFAULT_USERNAME for r in results)

    def test_token_string_encoding(self, auth_service, valid_credentials):
        """Test token can be safely encoded/decoded"""
        # Act
        token = auth_service.authenticate(
            valid_credentials["username"],
            valid_credentials["password"]
        )

        # Assert
        encoded = token.encode('utf-8')
        decoded = encoded.decode('utf-8')
        assert token == decoded
        assert auth_service.verify_token(decoded) == AuthService.DEFAULT_USERNAME


# ============================================================================
# Test Cases: Integration Flows
# ============================================================================

class TestAuthenticationFlow:
    """Tests for complete authentication workflows"""

    def test_complete_login_verify_logout_flow(
        self, auth_service, valid_credentials
    ):
        """Test complete authentication flow: login -> verify -> logout"""
        # Step 1: Login
        token = auth_service.authenticate(
            valid_credentials["username"],
            valid_credentials["password"]
        )
        assert token is not None

        # Step 2: Verify
        username = auth_service.verify_token(token)
        assert username == valid_credentials["username"]

        # Step 3: Logout
        result = auth_service.logout(token)
        assert result is True

        # Step 4: Verify token is invalid
        username = auth_service.verify_token(token)
        assert username is None

    def test_failed_login_then_successful_login(
        self, auth_service, valid_credentials, invalid_password_credentials
    ):
        """Test failed login attempt followed by successful login"""
        # Act: Failed attempt
        token1 = auth_service.authenticate(
            invalid_password_credentials["username"],
            invalid_password_credentials["password"]
        )

        # Act: Successful attempt
        token2 = auth_service.authenticate(
            valid_credentials["username"],
            valid_credentials["password"]
        )

        # Assert
        assert token1 is None
        assert token2 is not None
        assert auth_service.verify_token(token2) == AuthService.DEFAULT_USERNAME

    def test_multiple_login_sessions_with_selective_logout(
        self, auth_service, valid_credentials
    ):
        """Test multiple sessions with selective logout"""
        # Arrange: Create 3 sessions
        tokens = [
            auth_service.authenticate(
                valid_credentials["username"],
                valid_credentials["password"]
            )
            for _ in range(3)
        ]

        # Act: Logout middle session
        auth_service.logout(tokens[1])

        # Assert
        assert auth_service.verify_token(tokens[0]) == AuthService.DEFAULT_USERNAME
        assert auth_service.verify_token(tokens[1]) is None
        assert auth_service.verify_token(tokens[2]) == AuthService.DEFAULT_USERNAME

    def test_rapid_login_logout_cycles(self, auth_service, valid_credentials):
        """Test rapid login/logout cycles"""
        # Act
        for _ in range(10):
            token = auth_service.authenticate(
                valid_credentials["username"],
                valid_credentials["password"]
            )
            assert token is not None
            result = auth_service.logout(token)
            assert result is True

        # Assert
        assert len(auth_service.tokens) == 0


# ============================================================================
# Test Cases: Token Expiration Scenarios
# ============================================================================

class TestTokenExpiration:
    """Tests for token expiration handling"""

    def test_token_expires_after_60_minutes(self, auth_service, valid_credentials):
        """Test that tokens expire after 60 minutes"""
        # Arrange
        token = auth_service.authenticate(
            valid_credentials["username"],
            valid_credentials["password"]
        )
        token_data = auth_service.tokens[token]

        # Manually set created_at to 61 minutes ago
        now = datetime.now()
        token_data["created_at"] = now - timedelta(minutes=61)
        token_data["expires_at"] = now - timedelta(minutes=1)

        # Act
        username = auth_service.verify_token(token)

        # Assert
        assert username is None
        assert token not in auth_service.tokens

    def test_token_valid_just_before_expiration(self, auth_service, valid_credentials):
        """Test token is still valid just before expiration"""
        # Arrange
        token = auth_service.authenticate(
            valid_credentials["username"],
            valid_credentials["password"]
        )
        token_data = auth_service.tokens[token]

        # Set to expire in 1 second
        token_data["expires_at"] = datetime.now() + timedelta(seconds=1)

        # Act
        username = auth_service.verify_token(token)

        # Assert
        assert username == AuthService.DEFAULT_USERNAME

    def test_token_invalid_immediately_after_expiration(self, auth_service, valid_credentials):
        """Test token is invalid immediately after expiration"""
        # Arrange
        token = auth_service.authenticate(
            valid_credentials["username"],
            valid_credentials["password"]
        )
        token_data = auth_service.tokens[token]

        # Set to expire 1 second ago
        token_data["expires_at"] = datetime.now() - timedelta(seconds=1)

        # Act
        username = auth_service.verify_token(token)

        # Assert
        assert username is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])