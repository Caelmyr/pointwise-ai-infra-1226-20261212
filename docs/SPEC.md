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

`release` 接收 `request` 与 `snapshot`。现有完整发布要求 click/view/exchange 全部到达；预算按渠道信用精确分配且各渠道合计等于预算。凭证绑定 snapshot、pending shards、scope 和替代关系。partial snapshot 不能走完整发布。

## 读取

- `status`：campaign、cycle、收据、快照、凭证与活动凭证。
- `active`：当前预算凭证。
- `evidence`：按摘要读取归因快照。
- `history`、`integrity`：事件与引用完整性。

HTTP 同时提供 `GET /healthz` 与 `GET /routes`。
