"""微信发布 API 端点"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from wxai.core.deps import get_current_user
from wxai.db.session import get_db
from wxai.models.user import User
from wxai.schemas.wechat import (
    WeChatAccountCreate,
    WeChatAccountResponse,
    WeChatAccountUpdate,
    WeChatDraftCreate,
    WeChatDraftListResponse,
    WeChatDraftResponse,
    WeChatDraftUpdate,
    WeChatPublishRequest,
    WeChatScheduleRequest,
    WeChatSyncRequest,
)
from wxai.services.wechat_draft import WeChatDraftService
from wxai.services.wechat_scheduler import get_scheduler

router = APIRouter()


# ===== 微信账号管理 =====

@router.post("/accounts", response_model=WeChatAccountResponse, tags=["WeChat"])
async def create_wechat_account(
    account_data: WeChatAccountCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> WeChatAccountResponse:
    """创建微信账号"""
    from wxai.models.wechat import WeChatAccount
    from wxai.services.user import get_password_hash
    
    # 加密存储 AppSecret
    account = WeChatAccount(
        name=account_data.name,
        app_id=account_data.app_id,
        app_secret=get_password_hash(account_data.app_secret),
        author=account_data.author,
    )
    db.add(account)
    await db.commit()
    await db.refresh(account)
    return account


@router.get("/accounts", response_model=list[WeChatAccountResponse], tags=["WeChat"])
async def list_wechat_accounts(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[WeChatAccountResponse]:
    """获取微信账号列表"""
    from wxai.models.wechat import WeChatAccount
    from sqlalchemy import select
    
    result = await db.execute(select(WeChatAccount).where(WeChatAccount.is_active == True))
    return list(result.scalars().all())


@router.get("/accounts/{account_id}", response_model=WeChatAccountResponse, tags=["WeChat"])
async def get_wechat_account(
    account_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> WeChatAccountResponse:
    """获取微信账号详情"""
    from wxai.models.wechat import WeChatAccount
    from sqlalchemy import select
    
    result = await db.execute(select(WeChatAccount).where(WeChatAccount.id == account_id))
    account = result.scalar_one_or_none()
    if not account:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="微信账号不存在")
    return account


@router.put("/accounts/{account_id}", response_model=WeChatAccountResponse, tags=["WeChat"])
async def update_wechat_account(
    account_id: str,
    account_data: WeChatAccountUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> WeChatAccountResponse:
    """更新微信账号"""
    from wxai.models.wechat import WeChatAccount
    from wxai.services.user import get_password_hash
    from sqlalchemy import select
    
    result = await db.execute(select(WeChatAccount).where(WeChatAccount.id == account_id))
    account = result.scalar_one_or_none()
    if not account:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="微信账号不存在")
    
    if account_data.name:
        account.name = account_data.name
    if account_data.app_secret:
        account.app_secret = get_password_hash(account_data.app_secret)
    if account_data.author:
        account.author = account_data.author
    if account_data.is_active is not None:
        account.is_active = account_data.is_active
    
    await db.commit()
    await db.refresh(account)
    return account


# ===== 草稿管理 =====

@router.post("/drafts", response_model=WeChatDraftResponse, tags=["WeChat"])
async def create_draft(
    draft_data: WeChatDraftCreate,
    cover_image: UploadFile | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> WeChatDraftResponse:
    """创建草稿"""
    draft_service = WeChatDraftService(db)
    
    cover_image_data = None
    if cover_image:
        cover_image_data = await cover_image.read()
    
    draft = await draft_service.create_draft(
        account_id=draft_data.account_id,
        title=draft_data.title,
        content=draft_data.content,
        author=draft_data.author,
        digest=draft_data.digest,
        cover_image_url=draft_data.cover_image_url,
        cover_image_data=cover_image_data,
        theme=draft_data.theme,
        content_type=draft_data.content_type,
    )
    return draft


@router.get("/drafts", response_model=WeChatDraftListResponse, tags=["WeChat"])
async def list_drafts(
    account_id: str | None = None,
    status: str | None = None,
    offset: Annotated[int, Query(0, ge=0)] = 0,
    limit: Annotated[int, Query(20, ge=1, le=100)] = 20,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> WeChatDraftListResponse:
    """获取草稿列表"""
    draft_service = WeChatDraftService(db)
    drafts, total = await draft_service.list_drafts(account_id, status, offset, limit)
    return WeChatDraftListResponse(
        drafts=drafts,
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/drafts/{draft_id}", response_model=WeChatDraftResponse, tags=["WeChat"])
async def get_draft(
    draft_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> WeChatDraftResponse:
    """获取草稿详情"""
    draft_service = WeChatDraftService(db)
    draft = await draft_service.get_draft(draft_id)
    if not draft:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="草稿不存在")
    return draft


@router.put("/drafts/{draft_id}", response_model=WeChatDraftResponse, tags=["WeChat"])
async def update_draft(
    draft_id: str,
    draft_data: WeChatDraftUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> WeChatDraftResponse:
    """更新草稿"""
    draft_service = WeChatDraftService(db)
    draft = await draft_service.update_draft(
        draft_id=draft_id,
        title=draft_data.title,
        content=draft_data.content,
        author=draft_data.author,
        digest=draft_data.digest,
    )
    return draft


@router.delete("/drafts/{draft_id}", tags=["WeChat"])
async def delete_draft(
    draft_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    """删除草稿"""
    draft_service = WeChatDraftService(db)
    await draft_service.delete_draft(draft_id)
    return {"message": "草稿删除成功"}


# ===== 发布管理 =====

@router.post("/drafts/{draft_id}/publish", tags=["WeChat"])
async def publish_draft(
    draft_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    """发布草稿到微信公众号"""
    draft_service = WeChatDraftService(db)
    media_id = await draft_service.publish_to_wechat(draft_id)
    return {"message": "发布成功", "media_id": media_id}


@router.post("/drafts/schedule", tags=["WeChat"])
async def schedule_draft(
    schedule_request: WeChatScheduleRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    """定时发布草稿"""
    from wxai.models.wechat import WeChatDraft, DraftStatus
    from sqlalchemy import select
    
    # 更新草稿状态
    result = await db.execute(select(WeChatDraft).where(WeChatDraft.id == schedule_request.draft_id))
    draft = result.scalar_one_or_none()
    if not draft:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="草稿不存在")
    
    draft.status = DraftStatus.SCHEDULED
    draft.scheduled_time = schedule_request.scheduled_time
    await db.commit()
    
    # 添加到调度器
    scheduler = get_scheduler()
    await scheduler.schedule_draft(schedule_request.draft_id, schedule_request.scheduled_time, db)
    
    return {"message": "定时发布设置成功"}


@router.post("/drafts/{draft_id}/cancel-schedule", tags=["WeChat"])
async def cancel_schedule(
    draft_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    """取消定时发布"""
    from wxai.models.wechat import WeChatDraft, DraftStatus
    from sqlalchemy import select
    
    # 更新草稿状态
    result = await db.execute(select(WeChatDraft).where(WeChatDraft.id == draft_id))
    draft = result.scalar_one_or_none()
    if not draft:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="草稿不存在")
    
    draft.status = DraftStatus.DRAFT
    draft.scheduled_time = None
    await db.commit()
    
    # 从调度器移除
    scheduler = get_scheduler()
    await scheduler.cancel_schedule(draft_id)
    
    return {"message": "定时发布已取消"}


@router.post("/sync", tags=["WeChat"])
async def sync_drafts(
    sync_request: WeChatSyncRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, int]:
    """同步微信草稿列表"""
    draft_service = WeChatDraftService(db)
    count = await draft_service.sync_drafts(sync_request.account_id)
    return {"message": "同步成功", "count": count}


@router.get("/scheduled", tags=["WeChat"])
async def get_scheduled_drafts(
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    """获取所有定时发布的草稿"""
    scheduler = get_scheduler()
    return await scheduler.get_scheduled_drafts()
