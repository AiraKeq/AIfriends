"""删除好友或角色后的外部状态级联回收助手（记忆向量池、对话检查点与内存互斥锁）。"""
from __future__ import annotations

import logging
from typing import Iterable

from web.memory_store import clear_friend_all_memories
from web.views.friend.message.chat.graph import delete_friend_checkpoints
from web.views.friend.message.chat.service import cleanup_summary_lock

logger = logging.getLogger(__name__)


def cleanup_friends_external_state(friend_ids: Iterable[int]) -> dict[str, int]:
    """级联清理已删除好友在 LanceDB、检查点库（PostgreSQL/SQLite）与进程缓存中的残留数据。"""
    ids = sorted({int(fid) for fid in (friend_ids or ()) if fid is not None})
    if not ids:
        return {'friends_cleaned': 0, 'checkpoints_deleted': 0}

    memories_cleaned = 0
    for fid in ids:
        try:
            clear_friend_all_memories(fid)
            memories_cleaned += 1
        except Exception as exc:
            logger.warning('清理好友 %s 的记忆向量失败：%s', fid, exc)
        cleanup_summary_lock(fid)

    checkpoints_deleted = 0
    try:
        checkpoints_deleted = delete_friend_checkpoints(ids)
    except Exception as exc:
        logger.warning('清理好友 %s 的检查点失败：%s', ids, exc)

    return {
        'friends_cleaned': memories_cleaned,
        'checkpoints_deleted': checkpoints_deleted,
    }
