"""
Hook Manager - 분석 이벤트 시 자동 실행되는 Hook 관리
"""

from enum import Enum
from typing import Callable, List, Dict, Any
import traceback


class HookType(Enum):
    """Hook 타입 정의"""
    ON_START = "on_start"           # 분석 시작 시
    ON_PROGRESS = "on_progress"     # 진행률 업데이트 시 (5%마다)
    ON_CHECKPOINT = "on_checkpoint" # Checkpoint 저장 시
    ON_COMPLETE = "on_complete"     # 분석 완료 시
    ON_ERROR = "on_error"           # 에러 발생 시
    ON_RETRY = "on_retry"           # 재시도 시


class HookManager:
    """분석 이벤트 Hook 관리자"""

    def __init__(self):
        """초기화"""
        # Hook 타입별 callback 리스트
        self.hooks: Dict[HookType, List[Callable]] = {
            hook_type: [] for hook_type in HookType
        }

        # Hook 실행 로그
        self.execution_log: List[Dict[str, Any]] = []

    def register(self, hook_type: HookType, callback: Callable, name: str = None):
        """
        Hook 등록

        Args:
            hook_type: Hook 타입
            callback: 실행할 함수
            name: Hook 이름 (선택, 로깅용)

        Example:
            >>> hook_manager = HookManager()
            >>> hook_manager.register(
            ...     HookType.ON_COMPLETE,
            ...     lambda job_id, hands, **_: print(f"Complete: {len(hands)} hands")
            ... )
        """
        if not callable(callback):
            raise ValueError(f"callback must be callable, got {type(callback)}")

        self.hooks[hook_type].append({
            "name": name or callback.__name__,
            "func": callback
        })

        print(f"[HOOK] Registered {hook_type.value}: {name or callback.__name__}")

    def unregister(self, hook_type: HookType, name: str = None):
        """
        Hook 제거

        Args:
            hook_type: Hook 타입
            name: Hook 이름 (None이면 전체 제거)
        """
        if name:
            self.hooks[hook_type] = [
                h for h in self.hooks[hook_type] if h["name"] != name
            ]
        else:
            self.hooks[hook_type] = []

    def trigger(self, hook_type: HookType, **kwargs):
        """
        Hook 실행

        Args:
            hook_type: Hook 타입
            **kwargs: Hook 함수에 전달할 인자

        Example:
            >>> hook_manager.trigger(
            ...     HookType.ON_COMPLETE,
            ...     job_id="job_123",
            ...     hands=[...],
            ...     output_dir="output/job_123"
            ... )
        """
        hooks = self.hooks.get(hook_type, [])

        if not hooks:
            return

        print(f"\n[HOOK] Triggering {hook_type.value} ({len(hooks)} callbacks)")

        for hook in hooks:
            hook_name = hook["name"]
            hook_func = hook["func"]

            try:
                # Hook 실행
                result = hook_func(**kwargs)

                # 로그 기록
                self.execution_log.append({
                    "hook_type": hook_type.value,
                    "hook_name": hook_name,
                    "status": "success",
                    "result": result,
                    "kwargs": kwargs
                })

                print(f"       [OK] {hook_name}: Success")

            except Exception as e:
                # 에러 처리
                error_msg = f"{str(e)}\n{traceback.format_exc()}"

                self.execution_log.append({
                    "hook_type": hook_type.value,
                    "hook_name": hook_name,
                    "status": "error",
                    "error": error_msg,
                    "kwargs": kwargs
                })

                print(f"       [ERROR] {hook_name}: Error - {e}")

                # Hook 실행 실패해도 다음 Hook은 계속 실행 (fail-safe)
                continue

    def get_execution_log(self) -> List[Dict[str, Any]]:
        """
        Hook 실행 로그 조회

        Returns:
            실행 로그 리스트
        """
        return self.execution_log.copy()

    def clear_log(self):
        """실행 로그 초기화"""
        self.execution_log = []

    def list_hooks(self, hook_type: HookType = None) -> Dict[str, List[str]]:
        """
        등록된 Hook 목록 조회

        Args:
            hook_type: 특정 Hook 타입 (None이면 전체)

        Returns:
            Hook 타입별 이름 리스트
        """
        if hook_type:
            return {
                hook_type.value: [h["name"] for h in self.hooks[hook_type]]
            }
        else:
            return {
                ht.value: [h["name"] for h in hooks]
                for ht, hooks in self.hooks.items()
            }


# 싱글톤 인스턴스 (전역 사용)
_global_hook_manager: HookManager = None


def get_hook_manager() -> HookManager:
    """
    전역 HookManager 인스턴스 반환

    Returns:
        HookManager 싱글톤 인스턴스
    """
    global _global_hook_manager

    if _global_hook_manager is None:
        _global_hook_manager = HookManager()

    return _global_hook_manager
