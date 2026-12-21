"""workflow 客户端（hr 提交分流：单体直调 / 微服务 inner 双模式）

workflow 服务延迟 import（模块加载期不产生 hr→workflow 硬依赖，
workflow 缺席时仅业务调用时报错）。
"""

from sqlalchemy.ext.asyncio import AsyncSession

from framework.clients.inner_http_client import InnerHttpClient

# 请假流程契约键（hr 独立部署闭包不含 workflow 模块及其依赖组，禁止函数级
# import workflow 侧模板文件取值——两处须保持同值，改键双侧同步）
LEAVE_REQUEST_DEFINITION_KEY = "hr_leave_request"
LEAVE_REQUEST_BIZ_TYPE = LEAVE_REQUEST_DEFINITION_KEY


class WorkflowClient:
    """workflow 模块客户端"""

    def __init__(self, inner_url: str | None = None, inner_timeout: float = 30.0):
        self._http_client: InnerHttpClient | None = None
        if inner_url:
            self._http_client = InnerHttpClient(
                base_url=inner_url,
                timeout=inner_timeout,
                service_name="workflow",
                health_path="/health",
            )

    async def start_instance(
        self,
        session: AsyncSession,
        *,
        definition_key: str,
        form_data: dict,
        started_by: str,
        biz_type: str,
        biz_id: str,
        title: str | None = None,
    ) -> dict:
        """业务发起：返回 {instance_id, status, title}"""
        if self._http_client:
            return await self._http_client.post(
                "/workflow/inner/v1/instances",
                json={
                    "definition_key": definition_key,
                    "form_data": form_data,
                    "started_by": started_by,
                    "biz_type": biz_type,
                    "biz_id": biz_id,
                    "title": title,
                },
            )
        from workflow.services.instance_service import instance_service

        instance = await instance_service.start_instance(
            session,
            definition_key,
            form_data,
            started_by=started_by,
            biz_type=biz_type,
            biz_id=biz_id,
            title=title,
        )
        return {"instance_id": str(instance.id), "status": instance.status, "title": instance.title}

    async def terminate_instance_by_biz(
        self,
        session: AsyncSession,
        *,
        biz_type: str,
        biz_id: str,
        operator_id: str,
        comment: str | None = None,
    ) -> dict:
        """按业务单终止实例（撤销联动；无关联或非 running 幂等返回）"""
        if self._http_client:
            return await self._http_client.post(
                f"/workflow/inner/v1/instances/{biz_type}/{biz_id}/terminate",
                json={"operator_id": operator_id, "comment": comment},
            )
        from workflow.services.instance_service import instance_service

        instance = await instance_service.get_by_biz(session, biz_type=biz_type, biz_id=biz_id)
        if instance is None or instance.status != "running":
            return {"terminated": False}
        terminated = await instance_service.terminate_instance(
            session,
            str(instance.id),
            operator_id=operator_id,
            comment=(comment or "").strip() or "业务单撤销，流程联动终止",
        )
        return {"terminated": True, "instance_id": str(terminated.id), "status": terminated.status}


_workflow_client: WorkflowClient | None = None


def get_workflow_client() -> WorkflowClient:
    """获取 workflow 客户端实例（workflow_inner_url 未配置即单体模式）"""
    global _workflow_client
    if _workflow_client is None:
        from framework.configs import get_settings

        settings = get_settings()
        _workflow_client = WorkflowClient(
            inner_url=settings.inner_api.workflow_url,
            inner_timeout=settings.inner_api.workflow_timeout,
        )
    return _workflow_client
