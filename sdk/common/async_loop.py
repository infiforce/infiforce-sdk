import asyncio
import threading
from typing import Optional

class AsyncManager:
    def __init__(self):
        # 1. 创建一个新的 loop 对象
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self._run_loop, daemon=True)

    def _run_loop(self):
        # 2. 为当前子线程设置事件循环
        asyncio.set_event_loop(self.loop)
        try:
            # 3. 驱动循环，直到手动调用 loop.stop()
            print("Asyncio loop started in background thread.")
            self.loop.run_forever()
        finally:
            # 6. 关闭循环前的清理工作
            self.loop.close()
            print("Asyncio loop closed.")

    def run(self, fn):
        async def FnWrapper(fn):
            fn()
        return asyncio.run_coroutine_threadsafe(FnWrapper(fn), self.loop)

    def runAsync(self, fn):
        return asyncio.run_coroutine_threadsafe(fn, self.loop)

    def start(self):
        # 启动线程
        self.thread.start()

    def stop(self):
        # 停止循环（线程会随之结束）
        if self.loop:
            # 获取所有正在运行的任务并取消它们
            for task in asyncio.all_tasks(self.loop):
                task.cancel()
        self.loop.call_soon_threadsafe(self.loop.stop)

    def join(self, timeout: Optional[float] = None):
        """
        等待后台线程结束

        Args:
            timeout: 等待的超时时间, None 表示一直等待
        """
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout)
