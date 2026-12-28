# Notebook：有服務、頁面與工作的外掛

[English](README.md)

這是 III DevOps 外掛的範例，把外掛的每種功能各用一次：有資料庫的服務、專案裡的頁面、事件，以及工作。可以從這裡複製需要的
部分。它不適合實際使用。

這裡是[外掛範本](https://github.com/iiidevops-v3-templates/plugin-template)的 `notebook-example` 分支。還沒做過外掛的話，請先看 `master`
分支的[教學](https://github.com/iiidevops-v3-templates/plugin-template/blob/master/docs/tutorial.zh-TW.md)。只做 CI 掃描的外掛用不到這個範例。

需要 III DevOps 0.5.0 以上，而且站台要啟用外掛的容器服務。

## 它做什麼

每個專案會有一個頁面，成員可以新增筆記與檔案，也看得到平台告訴外掛的成員與事件。另外有兩個工作：

| 工作 | 啟動方式 | |
|---|---|---|
| `write_note` | 專案擁有者或系統管理員手動執行 | 示範每一種輸入欄位。將 `NOTEBOOK.md` 寫到專案的分支，也可以請專案的 AI 模型加一句摘要 |
| `summary` | 任何成員手動執行、每天 02:00（UTC），以及事件發生時 | 留下 `summary.txt`，記錄有哪些成員，以及是什麼啟動了它 |

## 檔案

| 想知道怎麼做 | 看這裡 |
|---|---|
| 宣告外掛包含什麼、可以做什麼 | `package/plugin.yaml` |
| 做一個跟著平台語言與佈景主題變化、並呼叫服務的頁面 | `package/ui/` |
| 服務與工作共用一個映像 | `image/Dockerfile`、`image/notebook/__main__.py` |
| 呼叫平台，並取得權杖 | `image/notebook/devops.py` |
| 回應請求，並確認請求來自平台 | `image/notebook/service.py` |
| 建立資料表，並在之後的版本修改 | `image/notebook/database.py` |
| 接收事件，並補上漏掉的 | `image/notebook/mirror.py` |
| 寫一個工作、留下檔案、使用專案的 AI 設定 | `image/notebook/job.py` |
| 取得專案的程式碼、commit 並推送 | `image/notebook/repository.py` |
| 建置映像，並將 digest 寫進外掛包 | `build.py` |

`plugin.schema.json` 讓編輯器認得 `plugin.yaml` 的欄位，內容取自平台 0.5.2。

## 建置與安裝

需要 Docker、Python 3.11 以上，以及放映像的映像庫。平台下載映像時不會登入，請用任何人都能讀取的映像庫，或請主機管理者先設定
登入資料。

```bash
git clone --branch notebook-example --single-branch https://github.com/iiidevops-v3-templates/plugin-template.git notebook
cd notebook
docker login registry.example.com
./build.py registry.example.com/acme/notebook
```

請把映像庫的網址換成您的。這支程式會建置並推送映像，再產生 `dist/notebook-1.0.0.zip`，裡面已寫好映像的 digest。接著以系統管理員身分：

1. 到「**系統設定 > 外掛管理**」上傳 zip，看過內容後核准。
2. 開啟它的設定，填寫 `password`。填什麼都可以，沒有地方會用到它。
3. 開啟外掛的開關，服務會在一分鐘內啟動。
4. 到「**專案列表**」選擇專案的「**編輯**」，在「**外掛**」分頁允許這個外掛。

專案的選單會多出「**外掛 > 筆記本（範例）**」，以及兩個工作。

要更新時，修改 `package/plugin.yaml` 的 `version`，再執行一次 `build.py`，上傳新的 zip。

## 改成自己的外掛

請先照原樣安裝一次，確認站台與映像庫都沒問題，再開始改：

- 修改 `package/plugin.yaml` 的 `name` 與 `title`。這個名稱也用在分支 `notebook/note`（在 `image/notebook/job.py` 與
  `package/plugin.yaml`）和 zip 的檔名（在 `build.py`）。
- `image: registry.example.com/notebook@sha256:000…` 這幾行不要改，`build.py` 會換成您的映像。
- 刪掉用不到的部分：先刪 `package/plugin.yaml` 裡的宣告，再刪對應的程式。不要頁面時，也要刪掉 `build.py` 裡用到
  `package/ui` 的幾行。
- 只要求需要的權限：刪掉用不到的 `scopes`、`events` 與 `egress`，可以的話也刪掉 `projects: all`。核准外掛的管理員會看到全部。
- 不要把權杖與密碼寫進 log。
- 同一個事件或工作可能會來兩次。`mirror.py` 的 `receive` 示範怎麼只處理一次。

## 授權

範例採用 [MIT 授權](LICENSE)；您做出來的外掛要用什麼授權，由您決定。
