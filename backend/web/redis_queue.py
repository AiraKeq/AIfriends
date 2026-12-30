"""基于 Redis List（LPUSH / BLMOVE）的轻量单进程内持久化异步任务队列。

设计目的：
1. 在 4 核 4G 单体环境下，将知识库向量入库与后台 10 轮记忆摘要放入 Redis List 持久化队列，
   仍复用已经预热加载 ONNX BGE 模型的唯一 gunicorn worker 内消费线程执行，避免多开进程导致内存翻倍。
2. 借助 pending + processing 双列表实现可靠的断点续跑：进程异常重启时未 ack 的任务保留在
   processing 列表，服务启动后自动回迁 pending 并核对数据库 pending 状态补入队列。
3. 未配置 REDIS_URL 或 Redis 不可用时返回 False，调用方无缝回退到 daemon 线程。
"""
from __future__ import annotations

import json
import logging
import sys
import threading
from pathlib import Path
from typing import Callable

from django.db import connections
from django.utils.timezone import now

from web.redis_client import get_redis_client, get_redis_error_types, redis_key

logger = logging.getLogger(__name__)


def _decode_item(raw) -> str | None:
    if raw is None:
        return None
    if isinstance(raw, bytes):
        return raw.decode('utf-8', errors='replace')
    return str(raw)


def _is_test_runtime() -> bool:
    return (
        'unittest' in sys.modules
        or 'pytest' in sys.modules
        or (len(sys.argv) > 1 and sys.argv[1] == 'test')
    )


class RedisListQueue:
    """支持 pending -> processing 原子转移与启动恢复的 Redis 列表任务队列。"""

    def __init__(self, name: str, handler: Callable[[dict], None]):
        self.name = name
        self.handler = handler
        self._stop_event = threading.Event()
        self._thread_lock = threading.Lock()
        self._thread: threading.Thread | None = None

    @property
    def pending_key(self) -> str:
        return redis_key(f'queue:{self.name}:pending')

    @property
    def processing_key(self) -> str:
        return redis_key(f'queue:{self.name}:processing')

    def enqueue(self, payload: dict) -> bool:
        client = get_redis_client()
        if client is None:
            return False
        raw = json.dumps(payload, ensure_ascii=False, sort_keys=True)
        try:
            client.lpush(self.pending_key, raw)
            if not _is_test_runtime():
                self.start_consumer()
            return True
        except get_redis_error_types() as exc:
            logger.warning('Redis 队列 %s 入队失败，将降级为本地后台线程: %s', self.name, exc)
            return False

    def queued_payloads(self) -> set[str]:
        client = get_redis_client()
        if client is None:
            return set()
        items: set[str] = set()
        try:
            for key in (self.pending_key, self.processing_key):
                for raw in client.lrange(key, 0, -1):
                    text = _decode_item(raw)
                    if text:
                        items.add(text)
        except get_redis_error_types() as exc:
            logger.warning('Redis 队列 %s 列表读取异常: %s', self.name, exc)
        return items

    def recover_interrupted(self) -> int:
        client = get_redis_client()
        if client is None:
            return 0
        recovered = 0
        try:
            for _ in range(10000):
                moved = None
                if hasattr(client, 'lmove'):
                    moved = client.lmove(self.processing_key, self.pending_key, 'RIGHT', 'RIGHT')
                else:
                    raw = _decode_item(client.rpop(self.processing_key))
                    if raw is not None:
                        client.rpush(self.pending_key, raw)
                        moved = raw
                if moved is None:
                    break
                recovered += 1
        except get_redis_error_types() as exc:
            logger.warning('Redis 队列 %s 启动回迁中断任务失败: %s', self.name, exc)
        if recovered:
            logger.info('Redis 队列 %s 已恢复 %d 条重启中断任务', self.name, recovered)
        return recovered

    def _pop_to_processing(self, client, timeout: int) -> str | None:
        if timeout > 0 and hasattr(client, 'blmove'):
            return _decode_item(client.blmove(self.pending_key, self.processing_key, timeout, 'RIGHT', 'LEFT'))
        if timeout > 0 and hasattr(client, 'brpoplpush'):
            return _decode_item(client.brpoplpush(self.pending_key, self.processing_key, timeout=timeout))
        if hasattr(client, 'lmove'):
            return _decode_item(client.lmove(self.pending_key, self.processing_key, 'RIGHT', 'LEFT'))
        return _decode_item(client.rpoplpush(self.pending_key, self.processing_key))

    def process_one(self, *, timeout: int = 1) -> bool:
        client = get_redis_client()
        if client is None:
            return False
        raw = None
        try:
            raw = self._pop_to_processing(client, timeout)
        except get_redis_error_types() as exc:
            logger.warning('Redis 队列 %s 拉取任务异常: %s', self.name, exc)
            self._stop_event.wait(1.0)
            return False
        if raw is None:
            return False

        try:
            payload = json.loads(raw)
        except (ValueError, TypeError) as exc:
            logger.warning('Redis 队列 %s 丢弃损坏任务数据: %s', self.name, exc)
            self._ack(client, raw)
            return True

        try:
            if isinstance(payload, dict):
                self.handler(payload)
        except Exception as exc:
            logger.exception('Redis 队列 %s 执行任务异常 (%s): %s', self.name, payload, exc)
        finally:
            self._ack(client, raw)
            connections.close_all()
        return True

    def _ack(self, client, raw: str) -> None:
        try:
            client.lrem(self.processing_key, 1, raw)
        except get_redis_error_types() as exc:
            logger.warning('Redis 队列 %s ack 清理失败: %s', self.name, exc)

    def _worker_loop(self) -> None:
        while not self._stop_event.is_set():
            if get_redis_client() is None:
                return
            self.process_one(timeout=1)

    def start_consumer(self) -> bool:
        if get_redis_client() is None:
            return False
        with self._thread_lock:
            if self._thread is not None and self._thread.is_alive():
                return True
            self._stop_event.clear()
            self._thread = threading.Thread(
                target=self._worker_loop,
                name=f'redis-queue-{self.name}',
                daemon=True,
            )
            self._thread.start()
            return True

    def stop_consumer(self, timeout: float = 2.0) -> None:
        self._stop_event.set()
        with self._thread_lock:
            thread = self._thread
            self._thread = None
        if thread is not None and thread.is_alive():
            thread.join(timeout=timeout)


def _handle_kb_index_task(payload: dict) -> None:
    from web.models.knowledge import KnowledgeDocument
    from web.views.knowledge.views import _process_document_index_and_activate

    doc_id = int(payload['doc_id'])
    user_profile_id = int(payload['user_profile_id'])
    char_scope = str(payload.get('char_scope') or 'global')
    doc = KnowledgeDocument.objects.filter(pk=doc_id).first()
    if doc is None or doc.status != 'pending':
        return
    _process_document_index_and_activate(doc_id, user_profile_id, char_scope, raise_on_error=False)


def _handle_summary_task(payload: dict) -> None:
    from web.views.friend.message.chat.service import _run_summary_update_background

    _run_summary_update_background(
        friend_id=int(payload['friend_id']),
        revision=int(payload['revision']),
        through_id=int(payload['through_id']),
        turn_id=payload.get('turn_id'),
        channel=str(payload.get('channel') or 'web'),
    )


_KB_QUEUE = RedisListQueue('kb_index', _handle_kb_index_task)
_SUMMARY_QUEUE = RedisListQueue('memory_summary', _handle_summary_task)


def enqueue_kb_index_task(doc_id: int, user_profile_id: int, char_scope: str) -> bool:
    return _KB_QUEUE.enqueue({
        'doc_id': int(doc_id),
        'user_profile_id': int(user_profile_id),
        'char_scope': str(char_scope or 'global'),
    })


def enqueue_summary_task(friend_id: int, revision: int, through_id: int, *, turn_id=None, channel: str = 'web') -> bool:
    return _SUMMARY_QUEUE.enqueue({
        'friend_id': int(friend_id),
        'revision': int(revision),
        'through_id': int(through_id),
        'turn_id': turn_id,
        'channel': str(channel or 'web'),
    })


def recover_and_start_kb_queue() -> dict[str, int]:
    """恢复中断的知识库异步入库任务，核对数据库 pending 状态并启动单进程内消费线程。"""
    from web.models.knowledge import KnowledgeDocument

    recovered = _KB_QUEUE.recover_interrupted()
    existing_raw = _KB_QUEUE.queued_payloads()
    requeued = 0
    failed = 0

    for doc in KnowledgeDocument.objects.filter(status='pending').order_by('id'):
        file_exists = False
        if doc.file:
            try:
                file_exists = Path(doc.file.path).exists()
            except (OSError, ValueError):
                file_exists = False
        if not file_exists:
            KnowledgeDocument.objects.filter(pk=doc.pk, status='pending').update(
                status='failed',
                is_active=False,
                error_message='服务重启前上传文件缺失，请删除后重新上传',
                update_time=now(),
            )
            failed += 1
            continue

        char_scope = str(doc.character_id) if doc.character_id else 'global'
        payload = {
            'doc_id': int(doc.pk),
            'user_profile_id': int(doc.owner_id),
            'char_scope': char_scope,
        }
        raw = json.dumps(payload, ensure_ascii=False, sort_keys=True)
        if raw not in existing_raw and _KB_QUEUE.enqueue(payload):
            existing_raw.add(raw)
            requeued += 1

    _KB_QUEUE.start_consumer()
    return {'recovered': recovered, 'requeued': requeued, 'failed': failed}


def recover_and_start_summary_queue() -> int:
    """恢复中断的记忆摘要后台任务并启动单进程内消费线程。"""
    recovered = _SUMMARY_QUEUE.recover_interrupted()
    _SUMMARY_QUEUE.start_consumer()
    return recovered


def stop_all_redis_queues(timeout: float = 2.0) -> None:
    """停止所有后台队列消费线程（测试或进程优雅退出用）。"""
    _KB_QUEUE.stop_consumer(timeout=timeout)
    _SUMMARY_QUEUE.stop_consumer(timeout=timeout)
