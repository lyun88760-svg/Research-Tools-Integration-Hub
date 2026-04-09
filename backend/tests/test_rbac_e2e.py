import pytest

@pytest.mark.asyncio
async def test_guest_can_read_tools(populated_api_client):
    """黑盒测试：访客（无身份）应能读取公开工具列表"""
    response = await populated_api_client.get("/api/tools")
    assert response.status_code == 200
    data = response.json()
    assert "tools" in data
    assert len(data["tools"]) > 0

@pytest.mark.asyncio
async def test_guest_cannot_create_tool(populated_api_client):
    """白盒测试边界：未登录用户将被阻断工具发布接口"""
    payload = {
        "category_id": 1,
        "github_repo": "test/guest-repo"
    }
    response = await populated_api_client.post("/api/tools", json=payload)
    # 应拦截为未授权
    assert response.status_code == 401

@pytest.mark.asyncio
async def test_user_cannot_create_approved_tool(populated_api_client, user_auth_headers):
    """白盒授权测试：普通用户没有直接创建上架工具的权限"""
    payload = {
        "category_id": 1,
        "github_repo": "test/user-repo"
    }
    response = await populated_api_client.post("/api/tools", json=payload, headers=user_auth_headers)
    # 普通用户跨级别访问管理员接口应当阻断为 403 Forbidden
    assert response.status_code == 403

@pytest.mark.asyncio
async def test_admin_can_create_tool(populated_api_client, admin_auth_headers):
    """黑盒/白盒测试：平台管理员直接创建新工具不受限"""
    payload = {
        "category_id": 1,
        "github_repo": "admin/new-repo",
        "official_url": "https://test.com",
        "license": "MIT",
        "translations": [
            {
                "locale": "en",
                "name": "Admin Tool",
                "description": "Created by Admin"
            }
        ]
    }
    response = await populated_api_client.post("/api/tools", json=payload, headers=admin_auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert data["github_repo"] == "admin/new-repo"

@pytest.mark.asyncio
async def test_user_can_comment(populated_api_client, user_auth_headers):
    """黑盒测试：普通已登录用户应当能正常提交评论数据"""
    payload = {
        "content": "This is a great tool, highly recommended!",
        "score": 5
    }
    # 对预建立的 tool_id=1 增加评论
    response = await populated_api_client.post("/api/tools/1/comments", json=payload, headers=user_auth_headers)
    assert response.status_code == 201 or response.status_code == 200
    data = response.json()
    assert data["content"] == payload["content"]

@pytest.mark.asyncio
async def test_guest_cannot_comment(populated_api_client):
    """白盒边界：未登录游客调用写接口应阻拦"""
    payload = {
        "content": "Guest comment attempt",
        "score": 1
    }
    response = await populated_api_client.post("/api/tools/1/comments", json=payload)
    assert response.status_code == 401

@pytest.mark.asyncio
async def test_admin_can_delete_comment_of_others(populated_api_client, user_auth_headers, admin_auth_headers):
    """黑盒+白盒进阶安全：用户发起评论后，管理员执行后台权限删除"""
    # 步骤一：用户创建评论
    payload = {
        "content": "I am a user making a comment.",
        "score": 3
    }
    post_res = await populated_api_client.post("/api/tools/1/comments", json=payload, headers=user_auth_headers)
    comment_data = post_res.json()
    comment_id = comment_data["id"]

    # 步骤二：管理员直接发起该条评论的硬删除
    del_res = await populated_api_client.delete(f"/api/tools/comments/{comment_id}", headers=admin_auth_headers)
    assert del_res.status_code == 200
