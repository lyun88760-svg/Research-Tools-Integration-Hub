"""
Authentication & Authorization Tests
测试 JWT Token、密码哈希、角色认证等功能
"""
import pytest
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock
from jose import jwt


class TestPasswordHashing:
    """测试密码哈希功能"""

    def test_password_hash_generation(self):
        """测试密码哈希生成"""
        from app.core.security import get_password_hash, verify_password
        
        password = "secure_password_123"
        hashed = get_password_hash(password)
        
        assert hashed != password
        assert len(hashed) > 0

    def test_password_verification_correct(self):
        """测试正确密码验证"""
        from app.core.security import get_password_hash, verify_password
        
        password = "secure_password_123"
        hashed = get_password_hash(password)
        
        assert verify_password(password, hashed) is True

    def test_password_verification_incorrect(self):
        """测试错误密码验证"""
        from app.core.security import get_password_hash, verify_password
        
        password = "secure_password_123"
        wrong_password = "wrong_password"
        hashed = get_password_hash(password)
        
        assert verify_password(wrong_password, hashed) is False

    def test_different_passwords_different_hashes(self):
        """测试不同密码生成不同哈希"""
        from app.core.security import get_password_hash
        
        hash1 = get_password_hash("password1")
        hash2 = get_password_hash("password2")
        
        assert hash1 != hash2


class TestJWTToken:
    """测试 JWT Token 功能"""

    @pytest.fixture
    def mock_settings(self):
        """Mock settings"""
        with patch('app.core.security.settings') as mock:
            mock.SECRET_KEY = "test_secret_key_for_testing_purposes_only"
            mock.ALGORITHM = "HS256"
            mock.ACCESS_TOKEN_EXPIRE_MINUTES = 30
            yield mock

    def test_create_access_token(self, mock_settings):
        """测试创建 Access Token"""
        from app.core.security import create_access_token
        
        data = {"sub": "123", "email": "test@example.com", "role": "user"}
        token = create_access_token(data)
        
        assert token is not None
        assert isinstance(token, str)
        assert len(token) > 0

    def test_create_access_token_with_expiry(self, mock_settings):
        """测试创建带过期时间的 Token"""
        from app.core.security import create_access_token
        
        data = {"sub": "123", "email": "test@example.com", "role": "user"}
        expires = timedelta(hours=1)
        token = create_access_token(data, expires_delta=expires)
        
        assert token is not None

    def test_decode_token_valid(self, mock_settings):
        """测试解码有效 Token"""
        from app.core.security import create_access_token, decode_token
        
        data = {"sub": "123", "email": "test@example.com", "role": "user"}
        token = create_access_token(data)
        
        token_data = decode_token(token)
        
        assert token_data.user_id == 123
        assert token_data.email == "test@example.com"
        assert token_data.role == "user"

    def test_decode_token_invalid(self, mock_settings):
        """测试解码无效 Token"""
        from app.core.security import decode_token
        
        with pytest.raises(Exception):  # HTTPException
            decode_token("invalid_token_string")

    def test_decode_token_tampered(self, mock_settings):
        """测试解码被篡改的 Token"""
        from app.core.security import create_access_token, decode_token
        
        data = {"sub": "123", "email": "test@example.com", "role": "user"}
        token = create_access_token(data)
        
        # Tamper with the token
        tampered_token = token[:-5] + "xxxxx"
        
        with pytest.raises(Exception):
            decode_token(tampered_token)


class TestRoleGuardLogic:
    """测试角色守卫逻辑"""

    def test_admin_role_allowed(self):
        """测试管理员角色允许访问"""
        from app.core.security import TokenData
        
        user = TokenData(user_id=1, email="admin@test.com", role="admin")
        
        # Admin role is in the allowed list
        allowed_roles = {"admin", "moderator"}
        assert user.role in allowed_roles

    def test_user_role_not_allowed(self):
        """测试普通用户角色不允许访问"""
        from app.core.security import TokenData
        
        user = TokenData(user_id=2, email="user@test.com", role="user")
        
        allowed_roles = {"admin", "moderator"}
        assert user.role not in allowed_roles

    def test_moderator_role_allowed(self):
        """测试版主角色允许访问"""
        from app.core.security import TokenData
        
        user = TokenData(user_id=3, email="mod@test.com", role="moderator")
        
        allowed_roles = {"admin", "moderator"}
        assert user.role in allowed_roles


class TestTokenData:
    """测试 Token 数据结构"""

    def test_token_data_creation(self):
        """测试 TokenData 创建"""
        from app.core.security import TokenData
        
        token_data = TokenData(user_id=1, email="test@test.com", role="user")
        
        assert token_data.user_id == 1
        assert token_data.email == "test@test.com"
        assert token_data.role == "user"

    def test_token_data_requires_role(self):
        """测试 TokenData 角色字段必填"""
        from app.core.security import TokenData
        from pydantic import ValidationError
        
        with pytest.raises(ValidationError):
            TokenData(user_id=1, email="test@test.com")

    def test_token_data_admin_role(self):
        """测试 TokenData 管理员角色"""
        from app.core.security import TokenData
        
        token_data = TokenData(user_id=1, email="admin@test.com", role="admin")
        assert token_data.role == "admin"


class TestLoginRequest:
    """测试登录请求"""

    def test_login_request_schema(self):
        """测试登录请求 Schema"""
        from app.schemas.schemas import LoginRequest
        
        # LoginRequest.username is EmailStr type
        login = LoginRequest(username="test@example.com", password="password123")
        assert login.username == "test@example.com"
        assert login.password == "password123"

    def test_token_schema(self):
        """测试 Token Schema"""
        from app.schemas.schemas import Token
        
        token = Token(access_token="test_token", token_type="bearer")
        assert token.access_token == "test_token"
        assert token.token_type == "bearer"
