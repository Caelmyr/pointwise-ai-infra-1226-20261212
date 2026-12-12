# AdLedger 归因预算台

    PYTHONPATH=src python3 -m unittest discover -s tests -v
    PYTHONPATH=src python3 -m adledger demo
    PYTHONPATH=src python3 -m adledger bench --size 2048 --repeats 8
    PYTHONPATH=src python3 -m adledger fuzz --size 83 --rounds 16

AdLedger 接收广告多触点归因的 click/view/exchange 分片，按事件身份跨分片去重，恢复渠道信用，检查分片覆盖，并把活动归因证据转化为精确预算凭证。

运行环境为 Python 3.11 标准库。SQLite WAL 保存收据、快照、预算凭证和活动状态。`demo` 跑通完整归因与预算签发；`bench` 输出快照合并吞吐、P95 与峰值内存；`fuzz` 随机切块验证信用不变。

## 操作

    PYTHONPATH=src python3 -m adledger --db /tmp/ad.db op status
    PYTHONPATH=src python3 -m adledger --db /tmp/ad.db op integrity
    PYTHONPATH=src python3 -m adledger --db /tmp/ad.db serve --host 127.0.0.1 --port 8080

`GET /healthz` 返回状态，`GET /routes` 列出业务 POST 操作。字段见 [接口说明](docs/SPEC.md)，模块职责见 [设计文档](docs/DESIGN.md)。

## 可选容器运行

    docker compose up --build

容器只启动一个 HTTP 服务，账本写入命名卷，默认监听 24540。
