"""Chạy colab-mcp (googlecolab/colab-mcp v1.0.2) với cổng WebSocket cố định thay vì cổng ngẫu nhiên.

Claude Code chạy trên máy chủ không có màn hình (code-server); trình duyệt Colab ở máy khác nối tới
localhost:<cổng> qua đường hầm SSH. Bản gốc gọi websockets.serve(port=0) nên cổng đổi mỗi lần khởi động; ở đây
thay port=0 bằng COLAB_MCP_PORT (mặc định 42455) để đường hầm luôn dùng một cổng.

  claude mcp add colab-mcp -e COLAB_MCP_PORT=42455 -- uvx --from git+https://github.com/googlecolab/colab-mcp@v1.0.2 \
      python /đường/dẫn/scripts/colab_mcp_fixed_port.py
"""

import functools
import os

import websockets

import colab_mcp
import colab_mcp.websocket_server as ws

_serve = websockets.serve


@functools.wraps(_serve)
def _serve_fixed(*args, **kwargs):
    if kwargs.get("port") == 0:
        kwargs["port"] = int(os.environ.get("COLAB_MCP_PORT", "42455"))
    return _serve(*args, **kwargs)


ws.websockets.serve = _serve_fixed

if __name__ == "__main__":
    colab_mcp.main()
