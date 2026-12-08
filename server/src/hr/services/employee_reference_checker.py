"""iam 用户删除引用反查检查器（hr 域）"""

from sqlalchemy.ext.asyncio import AsyncSession

from framework.reference import ReferenceHit, probe_reference
from hr.models import Employee


class HrUserReferenceChecker:
    """检查 hr 域内对 iam 用户的活跃引用（软删不计）

    仅守护员工绑定列 Employee.user_id（租户内唯一，开通账号后回填）；
    删用户前须先解除员工绑定或停用员工。
    """

    target = "iam.user"

    async def check(
        self, session: AsyncSession, tenant_id: str, target_id: str
    ) -> list[ReferenceHit]:
        hit = await probe_reference(
            session,
            model=Employee,
            column=Employee.user_id,
            value=target_id,
            tenant_id=tenant_id,
            module="hr",
            resource="employee",
            extra=(Employee.deleted_at.is_(None),),
        )
        return [hit] if hit else []
