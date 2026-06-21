.PHONY: install dev test lint clean setup start start-ui

# 安装依赖
install:
	uv sync

# 初始化 data 目录和数据库
setup:
	uv run python scripts/setup.py

# 启动后端（API + Watcher）
start:
	uv run python -m src.main

# 启动前端开发服务器
start-ui:
	cd web_ui && npm run dev

# 同时启动前后端
dev:
	@echo "启动后端 (127.0.0.1:8765)..."
	uv run python -m src.main &
	@echo "启动前端 (localhost:5173)..."
	cd web_ui && npm run dev

# 运行测试
test:
	uv run python -m pytest tests/ -v

# Lint 检查
lint:
	uv run ruff check src/ tests/

# 格式化
format:
	uv run ruff format src/ tests/

# 清理临时文件
clean:
	rm -rf __pycache__ src/**/__pycache__ .pytest_cache

# 导出依赖列表
lock:
	uv lock
