Alembic 迁移版本目录。

初始迁移生成方式：

    uv run alembic revision --autogenerate -m "initial schema"
    uv run alembic upgrade head

生成的版本文件请提交到本目录。
