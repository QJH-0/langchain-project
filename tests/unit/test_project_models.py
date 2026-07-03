"""项目模型单元测试"""

import pytest
from wxai.models.project import Project


def test_project_creation():
    """测试项目创建"""
    project = Project(
        title="测试项目",
        slug="test-project",
        description="这是一个测试项目",
        tech_stack=["Python", "FastAPI"],
        status="planning"
    )
    assert project.title == "测试项目"
    assert project.slug == "test-project"
    assert project.status == "planning"
    assert project.tech_stack == ["Python", "FastAPI"]
    assert project.is_featured is False
    assert project.is_pinned is False


def test_project_slug_generation():
    """测试 slug 生成"""
    project = Project(
        title="My Awesome Project",
        slug="test",
        description="描述",
        tech_stack=[]
    )
    generated_slug = project.generate_slug("Test Project with Spaces!")
    assert generated_slug == "test-project-with-spaces"


def test_github_url_validation():
    """测试 GitHub URL 验证"""
    project = Project(
        title="测试",
        slug="test",
        description="描述",
        tech_stack=[]
    )
    
    # 有效 URL
    project.github_url = "https://github.com/user/repo"
    assert project.validate_github_url() is True
    
    project.github_url = "https://www.github.com/user/repo"
    assert project.validate_github_url() is True
    
    # 无效 URL
    project.github_url = "https://gitlab.com/user/repo"
    assert project.validate_github_url() is False
    
    project.github_url = "invalid-url"
    assert project.validate_github_url() is False


def test_github_owner_repo_extraction():
    """测试 GitHub owner 和 repo 提取"""
    project = Project(
        title="测试",
        slug="test",
        description="描述",
        tech_stack=[]
    )
    
    project.github_url = "https://github.com/user/repo"
    owner, repo = project.get_github_owner_repo()
    assert owner == "user"
    assert repo == "repo"
    
    project.github_url = "https://www.github.com/user/repo/"
    owner, repo = project.get_github_owner_repo()
    assert owner == "user"
    assert repo == "repo"
    
    # 无效 URL
    project.github_url = "invalid-url"
    assert project.get_github_owner_repo() is None


def test_project_status_methods():
    """测试项目状态方法"""
    project = Project(
        title="测试",
        slug="test",
        description="描述",
        tech_stack=[]
    )
    
    # 规划中
    project.status = "planning"
    assert project.is_active() is True
    assert project.is_completed() is False
    
    # 进行中
    project.status = "in_progress"
    assert project.is_active() is True
    assert project.is_completed() is False
    
    # 已完成
    project.status = "completed"
    assert project.is_active() is False
    assert project.is_completed() is True
    
    # 已归档
    project.status = "archived"
    assert project.is_active() is False
    assert project.is_completed() is False
