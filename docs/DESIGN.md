# AdLedger 设计

广告投放的 click、view、exchange 日志可能跨分片重复或迟到。AdLedger 将事件身份、渠道信用、分片覆盖与预算凭证分开处理，避免先累加后去重造成预算超分。

| 子系统 | 职责 | 入口 |
|---|---|---|
| intake | 校验 campaign、cycle、shard、generation 与事件 | configure、upload |
| dedup | 跨分片 event 去重和来源追踪 | snapshot |
| credit | 精确渠道信用与占比 | snapshot |
| coverage | 必需 shard 完整性 | snapshot |
| snapshot | 封存信用证据 | snapshot、evidence |
| budget | 最大余数预算划拨凭证 | release、active |
| ledger | 原子保存收据、快照、凭证 | 全部写操作 |

数据依赖为 `intake → dedup → credit/coverage → snapshot → budget`。ledger 把活动预算和事件日志同事务提交，失败保持旧凭证。

分片最新 generation 形成当前快照；更高 revision 替换旧 shard。去重使用全局 event 身份；渠道总信用只来自唯一事件。预算分配保留整数总额，尾差按稳定顺序分配。
