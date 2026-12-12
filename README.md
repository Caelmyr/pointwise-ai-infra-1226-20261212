# AdLedger 归因预算台

    PYTHONPATH=src python3 -m unittest discover -s tests -v
    PYTHONPATH=src python3 -m adledger demo
    PYTHONPATH=src python3 -m adledger bench --size 2048 --repeats 8
    PYTHONPATH=src python3 -m adledger fuzz --size 83 --rounds 16

AdLedger 接收广告多触点归因的 click/view/exchange 分片，按事件身份跨分片去重，恢复渠道信用，检查分片覆盖，并把活动归因证据转化为精确预算凭证。

运行环境为 Python 3.11 标准库。SQLite WAL 保存收据、快照、预算凭证和活动状态。`demo` 跑通完整归因与预算签发；`bench` 输出快照合并吞吐、P95 与峰值内存；`fuzz` 随机切块与到达顺序验证信用与快照摘要不变。

## 迟到分片策略：deadline-voucher

策略在代码中固定（`adledger/policy.py`），调用方无法通过请求字段切换或关闭，任何额外字段（`policy`、`scope`、`require_complete`）都会被 400 拒收。

1. exchange 迟到时，click/view 证据立即封存为 partial 快照并签发 **provisional** 预算凭证：按当前渠道信用用最大余数法划拨，各渠道金额合计严格等于活动预算 100000，凭证 `pending_shards` 列出缺失分片并绑定该快照摘要。
2. 迟到分片到达后重建快照，用新的 `request` 再次 `release`，签发 **complete** 凭证并通过 `supersedes` 替代 provisional；同一快照不能重复发布，complete 凭证不可被替换。
3. 所有校验在状态变更前完成：发布失败（如未知快照）不写入、不替换旧活动预算，ledger generation 不变。
4. 凭证与活动状态持久化在 SQLite，重启后 `active` 读回同一凭证；`status`、`integrity` 公开策略名、证据摘要、pending shard 与预算范围（`budget_range`）。

`summer/c1` 的实际数字：partial 信用 search 9000 / social 6000 / display 5000（合计 20000）→ 划拨 45000 / 30000 / 25000；exchange 补齐后总信用 30000 → 正式划拨 search 30000 / social 43333 / display 26667，两次合计均为 100000。

## 操作

    PYTHONPATH=src python3 -m adledger --db /tmp/ad.db op status
    PYTHONPATH=src python3 -m adledger --db /tmp/ad.db op integrity
    PYTHONPATH=src python3 -m adledger --db /tmp/ad.db serve --host 127.0.0.1 --port 8080

`GET /healthz` 返回状态，`GET /routes` 列出业务 POST 操作。字段见 [接口说明](docs/SPEC.md)，模块职责见 [设计文档](docs/DESIGN.md)。

## 可选容器运行

    docker compose up --build

容器只启动一个 HTTP 服务，账本写入命名卷，默认监听 24540。
