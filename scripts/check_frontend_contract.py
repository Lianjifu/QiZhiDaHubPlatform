#!/usr/bin/env python3
"""前后端字段契约一致性校验。

把前端 `src/resources/*.ts` 里每个资源的表单字段，与后端 OpenAPI 里对应
创建接口的请求体字段逐条比对：

- 后端必填、前端表单没有 → 页面提交必然 422（阻断级）
- 前端表单有、后端不认     → 字段被静默忽略，用户以为存上了其实没存（阻断级）
- 前端少给可选字段         → 提示（不阻断）

用法：
    python scripts/check_frontend_contract.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESOURCES = ROOT / "frontend" / "src" / "resources"


def backend_schemas() -> dict[str, dict]:
    """path → {'create': {...}, 'update': {...}}，来自创建与更新接口的请求体。"""
    sys.path.insert(0, str(ROOT))
    from app.main import app  # noqa: PLC0415

    from app.core.config import settings

    schema = app.openapi()
    prefix = settings.api_prefix
    defs = schema["components"]["schemas"]
    result: dict[str, dict] = {}
    for path, ops in schema["paths"].items():
        post = ops.get("post")
        if not post:
            continue
        body = post.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema")
        if not body or "$ref" not in body:
            continue
        props = defs.get(body["$ref"].split("/")[-1], {})
        required = set(props.get("required", []))
        key = path[len(prefix) :] if path.startswith(prefix) else path
        result.setdefault(key, {})["create"] = {
            name: (name in required) for name in props.get("properties", {})
        }

    # 更新接口（PUT）的请求体
    for path, ops in schema["paths"].items():
        put = ops.get("put")
        if not put:
            continue
        body = put.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema")
        if not body or "$ref" not in body:
            continue
        props = defs.get(body["$ref"].split("/")[-1], {})
        key = path[len(prefix) :] if path.startswith(prefix) else path
        # 更新路径带 {item_id} 之类占位符，比对时去掉
        key = re.sub(r"/\{[^}]+\}$", "", key)
        result.setdefault(key, {})["update"] = set(props.get("properties", {}))
    return result


def frontend_fields() -> dict[str, dict]:
    """path → {字段名: 是否必填}，来自前端资源描述符。"""
    result: dict[str, dict] = {}
    for file in sorted(RESOURCES.glob("*.ts")):
        if file.name == "types.ts":
            continue
        text = file.read_text()
        # 以 path 为锚，切出该资源的 fields 块
        for match in re.finditer(r"path:\s*'([^']+)'", text):
            path = match.group(1)
            tail = text[match.end() : match.end() + 4000]
            block = tail.split("fields:", 1)
            if len(block) < 2:
                continue
            body = block[1].split("],\n", 1)[0] if "],\n" in block[1] else block[1][:1500]
            fields: dict[str, dict] = {}
            for field in re.finditer(r"\{\s*name:\s*'([^']+)'([^}]*)\}", body):
                flags = field.group(2)
                fields[field.group(1)] = {
                    "required": "required: true" in flags,
                    "create_only": "createOnly: true" in flags,
                    "edit_only": "editOnly: true" in flags,
                }
            if fields:
                result[path] = fields
    return result


def main() -> int:
    backend = backend_schemas()
    frontend = frontend_fields()

    errors: list[str] = []
    warnings: list[str] = []
    compared = 0

    for path, fe_fields in sorted(frontend.items()):
        be = backend.get(path)
        if be is None or "create" not in be:
            warnings.append(f"{path}：后端没有对应的 POST 创建接口，跳过比对")
            continue
        compared += 1
        create_fields = be["create"]
        update_fields = be.get("update", set())
        for name, required in sorted(create_fields.items()):
            fe = fe_fields.get(name)
            if fe is None:
                if required:
                    errors.append(f"{path}：后端必填字段「{name}」在前端表单里缺失，提交必然 422")
                else:
                    warnings.append(f"{path}：可选字段「{name}」前端未提供")
            elif fe["edit_only"]:
                errors.append(f"{path}：后端创建必填字段「{name}」在前端被设为仅编辑可填，新建必然 422")
        for name, fe in sorted(fe_fields.items()):
            if name in create_fields:
                continue
            if name in update_fields:
                if fe["create_only"]:
                    errors.append(f"{path}：前端字段「{name}」仅创建可填，但后端创建接口不认它")
                continue
            errors.append(f"{path}：前端字段「{name}」后端既不认创建也不认更新，会被静默忽略")

    print(f"比对资源 {compared} 个")
    for message in warnings:
        print(f"  提示 {message}")
    for message in errors:
        print(f"  阻断 {message}")
    print(f"\n阻断 {len(errors)} 项，提示 {len(warnings)} 项")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
