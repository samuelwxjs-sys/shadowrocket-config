# Shadowrocket 自动合并配置

这个仓库会每天自动拉取源配置 [sr_top500_banlist_ad.conf](https://johnshall.github.io/Shadowrocket-ADBlock-Rules-Forever/sr_top500_banlist_ad.conf)，并将你的自定义 DNS 与自定义规则无损合并，生成 `samshadowrocket.conf`。

## 以后怎么改配置？

直接在 GitHub 网页或手机 App 编辑下面两个文件并保存，GitHub Actions 会在十几秒内自动重新生成 `samshadowrocket.conf`：

- `custom_general.conf`：自定义 `[General]` 配置（如 `dns-server`、`direct-dns-server`）
- `custom_rules.txt`：自定义规则（会自动插到 `[Rule]` 最顶部，优先级最高）

之后在手机、Mac、路由器上点一下「更新配置」，所有设备就同步生效了（`raw.githubusercontent.com` 可能有最多约 5 分钟 CDN 缓存）。

## 自动更新时机

- 每天北京时间 **08:15**（UTC `00:15`）自动拉取最新源配置
- 每次修改 `custom_general.conf`、`custom_rules.txt`、`merge.py` 或 workflow 后**立即**重新生成
- 也可以在 **Actions → Sync Upstream Shadowrocket Config → Run workflow** 手动触发

## 所有设备统一订阅地址

```text
https://raw.githubusercontent.com/samuelwxjs-sys/shadowrocket-config/main/samshadowrocket.conf
```

> 本仓库为 Public（公开）仓库，请不要在仓库中保存任何节点链接、密码或 Token。
