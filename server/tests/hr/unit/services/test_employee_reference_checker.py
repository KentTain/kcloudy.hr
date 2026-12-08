"""hr 域 iam 用户引用反查检查器测试。

场景：iam 删用户前反查 hr 员工绑定（employees.user_id）。
WHEN：以 AsyncMock session 注入探测结果。
THEN：命中映射为 module=hr 的 ReferenceHit，未绑定员工返回空列表。
"""

from unittest.mock import AsyncMock, MagicMock

import pytest

from framework.reference import ReferenceHit
from hr.services.employee_reference_checker import HrUserReferenceChecker


def _result(rows):
    result = MagicMock()
    result.scalars.return_value.all.return_value = rows
    return result


@pytest.mark.asyncio
class TestHrUserReferenceChecker:
    async def test_no_employee_binding_returns_empty(self):
        """无员工绑定：返回空列表"""
        session = AsyncMock()
        session.execute = AsyncMock(return_value=_result([]))
        assert await HrUserReferenceChecker().check(session, "t1", "u-1") == []

    async def test_employee_binding_hit(self):
        """有员工绑定：资源 employee"""
        session = AsyncMock()
        session.execute = AsyncMock(return_value=_result(["emp-1", "emp-2"]))
        hits = await HrUserReferenceChecker().check(session, "t1", "u-1")
        assert hits == [
            ReferenceHit(module="hr", resource="employee", count=2, sample_ids=["emp-1", "emp-2"])
        ]
