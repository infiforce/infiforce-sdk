import asyncio
import websockets
import json
import logging

class JsonWebSocketClient:
    def __init__(self, uri):
        self.uri = uri
        self.ws = None
        self._is_connected = False
        self._send_queue = asyncio.Queue()
        self._stop_event = asyncio.Event()

    async def connect(self, event=None):
        """建立连接并启动收发循环，包含自动重连逻辑"""
        while not self._stop_event.is_set():
            try:
                async with websockets.connect(self.uri) as websocket:
                    self.ws = websocket
                    self._is_connected = True
                    logging.info(f"成功连接至: {self.uri}")
                    if event:
                        event.set()  # 通知连接成功
                    # 运行两个并发任务：接收消息和发送消息
                    # 使用 wait 等待其中一个任务结束（如断线）
                    done, pending = await asyncio.wait(
                        [
                            asyncio.create_task(self._listen_loop()),
                            asyncio.create_task(self._send_loop()),
                        ],
                        return_when=asyncio.FIRST_COMPLETED,
                    )
                    # 清理挂起的任务
                    for task in pending:
                        task.cancel()
                        await task

                    if event:
                        event.clear()  # 连接断开，重置事件

                    if self._stop_event.is_set():
                        logging.info("停止事件已设置，退出连接循环")
                        break

                    logging.warning("连接已断开，准备重连...")
            except asyncio.CancelledError:
                logging.info("连接任务被取消，退出连接循环")
            except Exception as e:
                logging.error(f"连接出错: {e}, 5秒后重试...")
            finally:
                self._is_connected = False
                if self._stop_event.is_set():
                    break
                await asyncio.sleep(5)

    async def _listen_loop(self):
        """内部接收循环 (等同于 on_message)"""
        """内部接收循环，可通过 stop_event 退出"""
        try:
            # 同时等待消息和停止事件
            while self.ws and not self._stop_event.is_set():
                try:
                    # 等待消息，但设置超时以便检查 stop_event
                    message = await asyncio.wait_for(
                        self.ws.recv(),
                        timeout=1.0  # 每秒检查一次停止事件
                    )

                    data = json.loads(message)
                    await self.on_message(data)

                except json.JSONDecodeError:
                    logging.warning(f"收到非JSON原始消息: {message}")
                except asyncio.TimeoutError:
                    # 超时正常，继续检查 stop_event
                    continue
        except Exception as e:
            logging.warning(f"listen loop error: {e}")
        except asyncio.CancelledError:
            logging.warning("listen loop cancelled")
        finally:
            logging.info("listen loop exited")

    async def _send_loop(self):
        """内部发送循环，监听队列并发送"""
        try:
            while self.ws and not self._stop_event.is_set():
                # 从队列中获取待发送的数据
                data = await self._send_queue.get()
                try:
                    await self.ws.send(data)
                    # logging.info(f"数据已发送: {data}")
                except Exception as e:
                    logging.error(f"发送失败: {e}")
                    # 可以在这里考虑将数据放回队列重新发送
                finally:
                    self._send_queue.task_done()
        except asyncio.CancelledError:
            logging.warning("send loop cancelled")
        finally:
            logging.info("send loop exited")

    async def send_json(self, data: str)-> bool:
        """外部调用的发送方法（非阻塞，仅放入队列）"""
        if not self._is_connected:
            return False
        await self._send_queue.put(data)
        return True

    async def on_message(self, data: dict):
        """
        处理接收到的JSON数据。
        建议子类重写此方法，或在初始化时传入回调函数。
        """
        print(f"收到业务逻辑数据: {data}")

    async def stop(self):
        """停止客户端"""
        self._stop_event.set()
        if self.ws:
            await self.ws.close()

# --- 使用示例 ---
class MyBusinessClient(JsonWebSocketClient):
    """通过继承来定义具体的业务处理逻辑"""
    async def on_message(self, data: dict):
        # 处理你的业务
        if data.get("type") == "welcome":
            print(">>> 成功登录服务器")
        else:
            print(f">>> 处理消息: {data}")

async def main():
    # 实例化
    client = MyBusinessClient("ws://localhost:8080")

    # 1. 启动客户端任务 (不阻塞当前协程)
    client_task = asyncio.create_task(client.connect())

    # 2. 模拟在不同时间点发送数据
    await asyncio.sleep(1) # 等待连接建立
    await client.send_json({"action": "subscribe", "topic": "news"})

    await asyncio.sleep(2)
    await client.send_json({"action": "ping", "id": 123})

    # 保持运行
    await client_task

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass