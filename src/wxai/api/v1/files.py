"""文件管理 API 端点"""

from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, File as FastAPIFile, Form, Query, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from wxai.core.deps import get_current_user
from wxai.db.session import get_db
from wxai.models.file import File
from wxai.models.user import User
from wxai.schemas.file import (
    FileDeleteResponse,
    FileListResponse,
    FileResponse,
    FileUploadResponse,
    PresignedUrlResponse,
)
from wxai.services.file import file_service
from wxai.services.storage import storage_service

router = APIRouter()


@router.post("/upload", response_model=FileUploadResponse, tags=["Files"])
async def upload_file(
    file: UploadFile = FastAPIFile(..., description="上传的文件"),
    uploaded_by: Annotated[str | None, Form(None)] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FileUploadResponse:
    """上传文件"""
    # 读取文件数据
    file_data = await file.read()
    
    # 转换为 BytesIO
    from io import BytesIO
    file_io = BytesIO(file_data)
    
    # 上传文件
    file_record = await file_service.upload_file(
        session=db,
        file_data=file_io,
        filename=file.filename or "unknown",
        content_type=file.content_type or "application/octet-stream",
        uploaded_by=uploaded_by or current_user.id,
    )
    
    # 构建响应
    return FileUploadResponse(
        id=file_record.id,
        filename=file_record.filename,
        original_filename=file_record.original_filename,
        file_size=file_record.file_size,
        mime_type=file_record.mime_type,
        file_type=file_record.file_type,
        file_url=storage_service._get_public_url(file_record.file_path),
        thumbnail_url=storage_service._get_public_url(file_record.thumbnail_path) if file_record.thumbnail_path else None,
        width=file_record.width,
        height=file_record.height,
        created_at=file_record.created_at,
    )


@router.get("", response_model=FileListResponse, tags=["Files"])
async def list_files(
    file_type: Annotated[str | None, Query(None, description="文件类型筛选")] = None,
    page: Annotated[int, Query(1, ge=1)] = 1,
    page_size: Annotated[int, Query(20, ge=1, le=100)] = 20,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FileListResponse:
    """获取文件列表"""
    files, total = await file_service.list_files(
        session=db,
        file_type=file_type,
        uploaded_by=current_user.id,
        page=page,
        page_size=page_size,
    )
    
    total_pages = (total + page_size - 1) // page_size
    
    # 构建响应
    file_responses = []
    for file_record in files:
        file_responses.append(FileResponse(
            id=file_record.id,
            filename=file_record.filename,
            original_filename=file_record.original_filename,
            file_size=file_record.file_size,
            mime_type=file_record.mime_type,
            file_type=file_record.file_type,
            file_hash=file_record.file_hash,
            storage_type=file_record.storage_type,
            width=file_record.width,
            height=file_record.height,
            thumbnail_url=storage_service._get_public_url(file_record.thumbnail_path) if file_record.thumbnail_path else None,
            metadata=file_record.metadata,
            uploaded_by=file_record.uploaded_by,
            download_count=file_record.download_count,
            last_accessed_at=file_record.last_accessed_at,
            created_at=file_record.created_at,
            updated_at=file_record.updated_at,
        ))
    
    return FileListResponse(
        items=file_responses,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/{file_id}", response_model=FileResponse, tags=["Files"])
async def get_file(
    file_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FileResponse:
    """获取文件详情"""
    file_record = await file_service.get_file(db, file_id)
    
    if not file_record:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="文件不存在")
    
    return FileResponse(
        id=file_record.id,
        filename=file_record.filename,
        original_filename=file_record.original_filename,
        file_size=file_record.file_size,
        mime_type=file_record.mime_type,
        file_type=file_record.file_type,
        file_hash=file_record.file_hash,
        storage_type=file_record.storage_type,
        width=file_record.width,
        height=file_record.height,
        thumbnail_url=storage_service._get_public_url(file_record.thumbnail_path) if file_record.thumbnail_path else None,
        metadata=file_record.metadata,
        uploaded_by=file_record.uploaded_by,
        download_count=file_record.download_count,
        last_accessed_at=file_record.last_accessed_at,
        created_at=file_record.created_at,
        updated_at=file_record.updated_at,
    )


@router.get("/{file_id}/url", response_model=PresignedUrlResponse, tags=["Files"])
async def get_file_url(
    file_id: str,
    expires: Annotated[int, Query(3600, ge=60, le=86400, description="过期时间（秒）")] = 3600,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PresignedUrlResponse:
    """获取文件预签名 URL"""
    file_record = await file_service.get_file(db, file_id)
    
    if not file_record:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="文件不存在")
    
    url = await file_service.get_file_url(db, file_id, timedelta(seconds=expires))
    
    if not url:
        from fastapi import HTTPException
        raise HTTPException(status_code=500, detail="生成预签名 URL 失败")
    
    from datetime import datetime
    return PresignedUrlResponse(
        file_id=file_record.id,
        filename=file_record.original_filename,
        url=url,
        expires_at=datetime.utcnow() + timedelta(seconds=expires),
    )


@router.delete("/{file_id}", response_model=FileDeleteResponse, tags=["Files"])
async def delete_file(
    file_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FileDeleteResponse:
    """删除文件"""
    file_record = await file_service.get_file(db, file_id)
    
    if not file_record:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="文件不存在")
    
    deleted = await file_service.delete_file(db, file_id, deleted_by=current_user.id)
    
    return FileDeleteResponse(
        id=file_id,
        filename=file_record.original_filename,
        deleted=deleted,
    )
