# AdLedger 接口

## 配置与分片

CLI 使用 `python3 -m adledger op ACTION JSON`，HTTP 使用 `POST /api/ACTION`。写请求可带 ledger `generation`。

`configure` 接收 `config`：campaign、cycle、预算、归因渠道和 required shards。

`upload` 接收：

```json
{
  "campaign": "summer",
  "cycle": "c1",
  "shard": "click",
  "generation": 1,
  "chunks": [[
    {"event": 1, "conversion": 101, "channel": "search", "credit": 4000}
  ]]
}
```

同一 event 重复且内容一致时合并；跨 shard 内容冲突时拒收。事件顺序和 chunk 切法不影响信用。

## 快照与预算

`snapshot` 取每个 shard 最新 generation，输出去重后的渠道信用、总信用、分片覆盖和来源。

`release` 接收 `request` 与 `snapshot`，只接受这两个字段。迟到分片策略固定为 `deadline-voucher`，请求携带 `policy`、`scope`、`require_complete` 等切换字段一律 400 拒收。

- 快照缺 shard 时立即签发 `scope=provisional` 凭证：`pending_shards` 列出缺失分片，按当前渠道信用用最大余数法划拨整个活动预算，各渠道合计严格等于活动预算。
- 快照完整时签发 `scope=complete` 凭证，`pending_shards` 为空；新凭证通过 `supersedes` 替代旧凭证。
- 同一 `request` 重放返回原结果且不增加 generation；同一 request 绑定别的 snapshot 被拒。
- 同一 snapshot 不能重复发布；已有 complete 凭证的活动周期不能再被替换。
- 所有校验先于状态变更，发布失败不替换旧活动预算。
- 发布结果含 `policy`、凭证、`evidence`（快照摘要）与 `budget_range`（min/max/total）。

## 读取

- `status`：`late_shard_policy`、campaign、cycle、收据、快照、凭证与活动凭证（含 scope、provisional、pending_shards、budget 与合计）。
- `active`：当前预算凭证（provisional 或 complete）。
- `evidence`：按摘要读取归因快照。
- `history`、`integrity`：事件与引用完整性，含凭证/证据 pending shard 一致性与预算守恒检查。

HTTP 同时提供 `GET /healthz` 与 `GET /routes`。
