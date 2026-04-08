"""Additional black-box API coverage for module-level routes."""

import pytest


class MockGitHubResponse:
    def __init__(self, status_code: int, payload):
        self.status_code = status_code
        self._payload = payload

    def json(self):
        return self._payload


class TestAuthBlackBox:
    @pytest.mark.asyncio
    async def test_register_login_me_and_refresh(self, populated_api_client):
        register_response = await populated_api_client.post(
            "/api/auth/register",
            json={
                "email": "new-user@test.com",
                "username": "newuser",
                "password": "password123",
            },
        )
        assert register_response.status_code == 201

        login_response = await populated_api_client.post(
            "/api/auth/login/json",
            json={"username": "new-user@test.com", "password": "password123"},
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        me_response = await populated_api_client.get("/api/auth/me", headers=headers)
        assert me_response.status_code == 200
        assert me_response.json()["email"] == "new-user@test.com"

        refresh_response = await populated_api_client.post("/api/auth/refresh", headers=headers)
        assert refresh_response.status_code == 200
        assert refresh_response.json()["token_type"] == "bearer"


class TestFavoritesAndHistoryBlackBox:
    @pytest.mark.asyncio
    async def test_favorites_lifecycle(self, populated_api_client, user_auth_headers):
        add_response = await populated_api_client.post("/api/favorites/1", headers=user_auth_headers)
        assert add_response.status_code == 200

        check_response = await populated_api_client.get("/api/favorites/check/1", headers=user_auth_headers)
        assert check_response.status_code == 200
        assert check_response.json()["is_favorited"] is True

        list_response = await populated_api_client.get("/api/favorites", headers=user_auth_headers)
        assert list_response.status_code == 200
        assert len(list_response.json()["favorites"]) == 1

        delete_response = await populated_api_client.delete("/api/favorites/1", headers=user_auth_headers)
        assert delete_response.status_code == 200

    @pytest.mark.asyncio
    async def test_history_lifecycle(self, populated_api_client, user_auth_headers):
        add_response = await populated_api_client.post("/api/history/1", headers=user_auth_headers)
        assert add_response.status_code == 200

        list_response = await populated_api_client.get("/api/history", headers=user_auth_headers)
        assert list_response.status_code == 200
        history = list_response.json()["history"]
        assert len(history) == 1

        history_id = history[0]["id"]
        delete_response = await populated_api_client.delete(
            f"/api/history/{history_id}",
            headers=user_auth_headers,
        )
        assert delete_response.status_code == 200

        repopulate_response = await populated_api_client.post("/api/history/2", headers=user_auth_headers)
        assert repopulate_response.status_code == 200
        clear_response = await populated_api_client.delete("/api/history", headers=user_auth_headers)
        assert clear_response.status_code == 200


class TestCommentsBlackBox:
    @pytest.mark.asyncio
    async def test_comments_user_and_admin_flow(
        self,
        populated_api_client,
        user_auth_headers,
        admin_auth_headers,
    ):
        create_response = await populated_api_client.post(
            "/api/tools/1/comments",
            headers=user_auth_headers,
            json={"content": "Great tool", "rating": 5},
        )
        assert create_response.status_code == 200
        comment_id = create_response.json()["id"]

        list_response = await populated_api_client.get("/api/tools/1/comments")
        assert list_response.status_code == 200
        assert list_response.json()["total"] == 1

        update_response = await populated_api_client.put(
            f"/api/tools/comments/{comment_id}",
            headers=user_auth_headers,
            json={"content": "Updated review", "rating": 4},
        )
        assert update_response.status_code == 200
        assert update_response.json()["is_edited"] is True

        admin_list_response = await populated_api_client.get(
            "/api/admin/comments",
            headers=admin_auth_headers,
        )
        assert admin_list_response.status_code == 200
        assert admin_list_response.json()["total"] == 1

        pin_response = await populated_api_client.patch(
            f"/api/admin/comments/{comment_id}/pin",
            headers=admin_auth_headers,
        )
        assert pin_response.status_code == 200

        delete_response = await populated_api_client.delete(
            f"/api/admin/comments/{comment_id}",
            headers=admin_auth_headers,
        )
        assert delete_response.status_code == 200


class TestSettingsTranslationsAndMonitoringBlackBox:
    @pytest.mark.asyncio
    async def test_settings_update_and_get(self, populated_api_client, admin_auth_headers):
        update_response = await populated_api_client.put(
            "/api/admin/settings/TEST_SETTING",
            headers=admin_auth_headers,
            json={"value": "enabled"},
        )
        assert update_response.status_code == 200
        assert update_response.json()["key"] == "TEST_SETTING"

        get_response = await populated_api_client.get(
            "/api/admin/settings/TEST_SETTING",
            headers=admin_auth_headers,
        )
        assert get_response.status_code == 200
        assert get_response.json()["value"] == "enabled"

    @pytest.mark.asyncio
    async def test_translations_public_and_admin_crud(self, populated_api_client, admin_auth_headers):
        public_response = await populated_api_client.get("/api/translations/all")
        assert public_response.status_code == 200
        assert "en" in public_response.json()

        create_response = await populated_api_client.post(
            "/api/translations/",
            headers=admin_auth_headers,
            json={
                "locale": "en",
                "section": "test",
                "key": "hello",
                "value": "Hello",
            },
        )
        assert create_response.status_code == 201
        translation_id = create_response.json()["id"]

        update_response = await populated_api_client.put(
            f"/api/translations/{translation_id}",
            headers=admin_auth_headers,
            json={"value": "Hello world"},
        )
        assert update_response.status_code == 200
        assert update_response.json()["value"] == "Hello world"

        delete_response = await populated_api_client.delete(
            f"/api/translations/{translation_id}",
            headers=admin_auth_headers,
        )
        assert delete_response.status_code == 204

    @pytest.mark.asyncio
    async def test_monitoring_endpoints(self, populated_api_client):
        health_response = await populated_api_client.get("/monitoring/health")
        assert health_response.status_code == 200
        assert "status" in health_response.json()

        readiness_response = await populated_api_client.get("/monitoring/readiness")
        assert readiness_response.status_code == 200

        config_response = await populated_api_client.get("/monitoring/config")
        assert config_response.status_code == 200
        assert "features" in config_response.json()


class TestSubmissionsUsersAndAdminToolsBlackBox:
    @pytest.mark.asyncio
    async def test_submission_create_and_admin_review(
        self,
        populated_api_client,
        user_auth_headers,
        admin_auth_headers,
    ):
        create_response = await populated_api_client.post(
            "/api/submissions/",
            headers=user_auth_headers,
            json={
                "name": "Submitted Tool",
                "description": "Submitted from black-box test",
                "github_repo": "submitter/tool",
                "official_url": "https://submitter.example.com",
                "category_id": 1,
            },
        )
        assert create_response.status_code == 201
        submission_id = create_response.json()["id"]

        list_response = await populated_api_client.get("/api/submissions/", headers=user_auth_headers)
        assert list_response.status_code == 200
        assert list_response.json()["total"] == 1

        detail_response = await populated_api_client.get(
            f"/api/submissions/{submission_id}",
            headers=user_auth_headers,
        )
        assert detail_response.status_code == 200

        pending_response = await populated_api_client.get(
            "/api/admin/tools/submissions/pending",
            headers=admin_auth_headers,
        )
        assert pending_response.status_code == 200
        assert pending_response.json()["total"] == 1

        approve_response = await populated_api_client.post(
            f"/api/admin/tools/submissions/{submission_id}/approve",
            headers=admin_auth_headers,
        )
        assert approve_response.status_code == 200
        assert approve_response.json()["status"] == "approved"

    @pytest.mark.asyncio
    async def test_users_admin_endpoints(self, populated_api_client, admin_auth_headers):
        list_response = await populated_api_client.get("/api/admin/users", headers=admin_auth_headers)
        assert list_response.status_code == 200
        assert list_response.json()["total"] >= 2

        detail_response = await populated_api_client.get("/api/admin/users/1", headers=admin_auth_headers)
        assert detail_response.status_code == 200
        assert detail_response.json()["email"] == "user@test.com"

        role_response = await populated_api_client.patch(
            "/api/admin/users/1/role",
            headers=admin_auth_headers,
            json={"role": "moderator"},
        )
        assert role_response.status_code == 200
        assert role_response.json()["role"] == "moderator"

        status_response = await populated_api_client.patch(
            "/api/admin/users/1/status",
            headers=admin_auth_headers,
            json={"is_active": False},
        )
        assert status_response.status_code == 200
        assert status_response.json()["is_active"] is False

    @pytest.mark.asyncio
    async def test_tools_admin_categories_and_url_mappings(self, populated_api_client, admin_auth_headers):
        tools_response = await populated_api_client.get("/api/admin/tools/", headers=admin_auth_headers)
        assert tools_response.status_code == 200
        assert tools_response.json()["total"] >= 3

        create_category_response = await populated_api_client.post(
            "/api/admin/tools/categories",
            headers=admin_auth_headers,
            json={
                "name_en": "Pipelines",
                "name_zh": "流程",
                "slug": "pipelines",
                "icon": "pipe",
                "sort_order": 9,
            },
        )
        assert create_category_response.status_code == 201
        category_id = create_category_response.json()["id"]

        list_categories_response = await populated_api_client.get(
            "/api/admin/tools/categories",
            headers=admin_auth_headers,
        )
        assert list_categories_response.status_code == 200

        delete_category_response = await populated_api_client.delete(
            f"/api/admin/tools/categories/{category_id}",
            headers=admin_auth_headers,
        )
        assert delete_category_response.status_code == 204

        create_mapping_response = await populated_api_client.post(
            "/api/admin/tools/url-mappings",
            headers=admin_auth_headers,
            json={
                "github_repo": "example/project",
                "official_url": "https://example.org",
                "source": "manual",
            },
        )
        assert create_mapping_response.status_code == 201
        mapping_id = create_mapping_response.json()["id"]

        list_mappings_response = await populated_api_client.get(
            "/api/admin/tools/url-mappings",
            headers=admin_auth_headers,
        )
        assert list_mappings_response.status_code == 200
        assert len(list_mappings_response.json()) == 1

        delete_mapping_response = await populated_api_client.delete(
            f"/api/admin/tools/url-mappings/{mapping_id}",
            headers=admin_auth_headers,
        )
        assert delete_mapping_response.status_code == 204

    @pytest.mark.asyncio
    async def test_tools_admin_duplicate_create_returns_conflict(self, populated_api_client, admin_auth_headers):
        response = await populated_api_client.post(
            "/api/admin/tools/",
            headers=admin_auth_headers,
            json={
                "category_id": 1,
                "github_repo": "test/tool1",
                "official_url": "https://duplicate.example.com",
                "programming_language": "Python",
                "license": "MIT",
                "status": "approved",
                "translations": [
                    {
                        "locale": "en",
                        "name": "Duplicate Tool",
                        "description": "Should conflict with seeded tool",
                    }
                ],
            },
        )
        assert response.status_code == 409


class TestExternalBoundaryBlackBox:
    @pytest.mark.asyncio
    async def test_github_repo_endpoint_with_mocked_responses(self, populated_api_client, monkeypatch):
        class FakeGitHubClient:
            async def __aenter__(self):
                return self

            async def __aexit__(self, exc_type, exc, tb):
                return False

            async def get(self, url, headers=None, params=None):
                if url.endswith("/repos/openai/gpt"):
                    return MockGitHubResponse(
                        200,
                        {
                            "full_name": "openai/gpt",
                            "name": "gpt",
                            "description": "Mock repository",
                            "html_url": "https://github.com/openai/gpt",
                            "stargazers_count": 123,
                            "forks_count": 45,
                            "watchers_count": 67,
                            "language": "Python",
                            "license": {"name": "MIT"},
                            "topics": ["ai", "nlp"],
                            "created_at": "2024-01-01T00:00:00Z",
                            "updated_at": "2024-01-02T00:00:00Z",
                            "pushed_at": "2024-01-03T00:00:00Z",
                            "default_branch": "main",
                        },
                    )
                if url.endswith("/repos/openai/gpt/releases/latest"):
                    return MockGitHubResponse(
                        200,
                        {
                            "tag_name": "v1.2.3",
                            "name": "v1.2.3",
                            "published_at": "2024-01-04T00:00:00Z",
                            "html_url": "https://github.com/openai/gpt/releases/v1.2.3",
                            "zipball_url": "https://example.com/zip",
                            "tarball_url": "https://example.com/tar",
                            "body": "Mock release",
                        },
                    )
                return MockGitHubResponse(404, {})

        monkeypatch.setattr("app.api.github.httpx.AsyncClient", lambda timeout=30.0: FakeGitHubClient())

        response = await populated_api_client.get("/api/github/repo/openai/gpt")
        assert response.status_code == 200
        data = response.json()
        assert data["repo_info"]["full_name"] == "openai/gpt"
        assert data["latest_tag"] == "v1.2.3"

    @pytest.mark.asyncio
    async def test_admin_crawler_sync_status(self, populated_api_client, admin_auth_headers):
        response = await populated_api_client.get(
            "/api/admin/crawler/sync/status",
            headers=admin_auth_headers,
        )
        assert response.status_code == 200
        assert "running" in response.json()
