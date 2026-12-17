"""ai 通道 LLM 客户端（hr → ai inner 零依赖消费）

经通用 LLM API `/ai/inner/v1/llm/chat/completions` 调租户平台模型
（model=逻辑名 default，服务端经平台设置槽位路由）。基地址解析走 framework
统一模块 inner 地址注册表：`ai_inner_url` 配置 > 自身端口回退（单体形态下
ai 模块进程内自持该端点）。AI 失败不阻断业务主流程——异常透传由调用方决定降级姿势。
"""

from __future__ import annotations

from typing import Any

import httpx

_TIMEOUT_SECONDS = 90.0


def _default_ai_inner_base() -> str:
    try:
        from framework.configs import get_settings

        url = get_settings().inner_api.ai_url
        if url:
            return str(url).rstrip("/")
    except Exception:
        pass
    try:
        from framework.configs import get_settings

        return f"http://127.0.0.1:{get_settings().server.port}"
    except Exception:
        return "http://127.0.0.1:8080"


async def llm_chat(
    tenant_id: str,
    messages: list[dict[str, str]],
    *,
    model: str = "default",
    timeout: float = _TIMEOUT_SECONDS,
) -> str:
    """非流式 chat completion，返回首条回复文本。

    HTTP/包络/模型路由失败均抛异常（httpx.HTTPError / RuntimeError）。
    """
    base = _default_ai_inner_base()
    async with httpx.AsyncClient(base_url=base, timeout=timeout) as client:
        response = await client.post(
            "/ai/inner/v1/llm/chat/completions",
            headers={"X-Tenant-Id": tenant_id, "Content-Type": "application/json"},
            json={"model": model, "messages": messages, "stream": False},
        )
    if response.status_code != 200:
        raise RuntimeError(
            f"ai inner llm 调用失败 status={response.status_code} body={response.text[:200]}"
        )
    data: dict[str, Any] = response.json()
    error = data.get("error")
    if error:
        raise RuntimeError(f"ai inner llm 返回错误: {error}")
    choices = data.get("choices") or []
    if not choices:
        raise RuntimeError("ai inner llm 返回空 choices")
    content = choices[0].get("message", {}).get("content")
    if not content:
        raise RuntimeError("ai inner llm 返回空 content")
    return str(content)


async def resolve_prompt(
    key: str, fallback: str, tenant_id: str, variables: dict[str, Any] | None = None
) -> str:
    """经 ai inner 提示词解析端点取提示词（提示词统一管理批 2）。

    端点不可达或未注册（独立部署形态 ai 宿主未装载 hr 模块）时回落
    本地内置默认并按契约槽本地渲染，行为与硬编码时代一致。"""
    try:
        async with httpx.AsyncClient(
            base_url=_default_ai_inner_base(), timeout=15.0
        ) as client:
            response = await client.post(
                "/ai/inner/v1/prompts/resolve",
                headers={"X-Tenant-Id": tenant_id},
                json={"key": key, "locale": "zh", "variables": variables or {}},
            )
        if response.status_code != 200:
            return fallback
        data: dict[str, Any] = response.json()
        if data.get("code") == 200 and (data.get("data") or {}).get("content"):
            return str(data["data"]["content"])
    except Exception:
        pass
    for name, value in (variables or {}).items():
        fallback = fallback.replace("{" + name + "}", str(value))
    return fallback
