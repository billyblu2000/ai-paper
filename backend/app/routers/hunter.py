from fastapi import APIRouter

router = APIRouter()


@router.post("/trigger")
async def trigger_hunter():
    """手动触发一次采集任务"""
    # TODO: 实现手动触发采集
    return {
        "success": False,
        "message": "功能开发中"
    }


@router.get("/status")
async def get_hunter_status():
    """获取采集任务状态"""
    # TODO: 实现状态查询
    return {
        "running": False,
        "last_run": None,
        "next_run": None,
        "papers_collected": 0
    }
