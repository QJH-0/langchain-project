@echo off
echo ============================================
echo 数据库初始化脚本
echo ============================================

echo.
echo 检查环境配置...
if not exist .env (
    echo 未找到 .env 文件，正在从 .env.example 创建...
    if exist .env.example (
        copy .env.example .env >nul
        echo .env 文件已创建，请根据需要修改配置
    ) else (
        echo 错误: .env.example 文件不存在，请手动创建 .env 文件
        pause
        exit /b 1
    )
)

echo.
echo 设置 PYTHONPATH...
set PYTHONPATH=%cd%\src;%PYTHONPATH%

echo.
echo 检查 Python 依赖...
python -c "import alembic" 2>nul
if errorlevel 1 (
    echo 错误: Alembic 未安装，请运行 pip install -e ".[dev]"
    pause
    exit /b 1
)

echo.
echo 执行数据库迁移...
alembic upgrade head

echo.
echo 数据库初始化完成！
pause
