# 外掛範本

[English](README.md)

一個可以直接安裝的 III DevOps 外掛，從這裡開始做您自己的外掛。它會在專案的 pipeline 加上一個掃描，找出程式碼裡的
`TODO` 與 `FIXME`，並在平台上顯示成一份報告。建立後不用先填任何設定。

**第一次做外掛，請看[教學](docs/tutorial.zh-TW.md)**：從建立專案開始，一步一步做到看見報告，不用在電腦上安裝任何工具。

已經知道流程的話：

1. 修改 `plugin.yaml` 與 `ci/scan.yml`，然後推送。
2. 等 pipeline 完成，到 GitLab 開啟 `plugin::package` 這個 job，選擇 **Download**，下載的 zip 就是外掛包。
3. 請系統管理員到「**系統設定 > 外掛管理**」上傳。

## 檔案

| 檔案 | 用途 |
|---|---|
| `plugin.yaml` | 外掛的名稱、版本，以及它包含什麼 |
| `ci/scan.yml` | 掃描的 CI job |
| `docs/tutorial.zh-TW.md` | 教學，以及「我想做什麼」對照表 |
| `docs/specification.md` | 完整規格（英文）：外掛能包含什麼，以及程式能從平台拿到什麼 |
| `docs/plugin.schema.json` | 讓編輯器認得 `plugin.yaml` 的欄位。內容取自平台 0.6.0-beta.1 |
| `.jobs/package.gitlab-ci.yml` | 檢查 `plugin.yaml`，並打包成 zip |
| `.gitlab-ci.yml`、`iiidevops/` | 由平台使用，請保留 |

外掛包裡只有 `plugin.yaml` 與 `ci/`，其他檔案不會放進去。

## 需要的環境

- III DevOps 0.5.0 以上。
- CI job 要能下載 `python:3.14-slim` 映像，並從 PyPI 安裝檢查工具。不能連外網的站台，請看教學的
  [不能連外網的站台](docs/tutorial.zh-TW.md#不能連外網的站台)。

## 授權

範本採用 [MIT 授權](LICENSE)；您做出來的外掛要用什麼授權，由您決定。
