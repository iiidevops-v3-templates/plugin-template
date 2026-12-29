# 教學：做一個外掛

[English](tutorial.md)

這份教學給沒寫過外掛的人看。您會先把範本原樣裝起來，看到一份報告，再把它改成自己的掃描工具。

1. [做出第一個外掛](#1-做出第一個外掛)
2. [改成自己的掃描工具](#2-改成自己的掃描工具)
3. [加設定](#3-加設定)
4. [更新版本](#4-更新版本)

另外還有[我想做什麼](#我想做什麼)、[上傳被拒絕時](#上傳被拒絕時)與[不能連外網的站台](#不能連外網的站台)。

**開始前需要：**

- 平台帳號，並且可以新增專案（專案經理或系統管理員）。
- 一位系統管理員，幫您上傳與核准外掛。如果您就是系統管理員，可以自己來。

先認識三個名詞：

| 名詞 | 意思 |
|---|---|
| pipeline | 推送程式碼後，GitLab 自動執行的一連串工作 |
| job | pipeline 裡的其中一個工作，在容器裡執行指令 |
| 外掛包 | 上傳到平台的 zip 檔，裡面有 `plugin.yaml` 和它用到的檔案 |

## 1. 做出第一個外掛

### 建立專案

1. 在平台開啟「**專案列表**」，選擇「**新增專案**」。
2. 填寫 ID、名稱與日期。
3. 在「**開發範本**」選「**公開範本**」（0.5.x 顯示 **Public**），再選 **Plugin Template**。找不到時，請系統管理員到
   「**系統設定 > 平台設定 > 專案範本**」同步。「**版本**」留空，不用選。
4. 選擇「**確認**」，等候建立完成。

### 下載外掛包

1. 在側邊欄選剛建立的專案，開啟「**CI/CD > Pipelines**」。清單裡會有一筆 pipeline，是建立專案時自動執行的。
   等它變成成功，通常要一到三分鐘。

   清單是空的時候，請先做一次[修改檔案](#在瀏覽器修改檔案)，例如在 `plugin.yaml` 的 `author` 填上您的名字。
2. 選擇分支旁的提交編號，例如 `1a2b3c4d`，會在新分頁開啟 GitLab 的那一筆 commit。如果看到 GitLab 的登入頁，請選
   「**Keycloak**」，就會用平台的帳號登入。
3. 在 commit 的頁面選擇「**Pipeline #…**」，再選擇 `plugin::package` 這個 job。
4. 在右側的 **Job artifacts** 選擇 **Download**。

您會得到一個以專案命名的 zip 檔，這就是外掛包，**不要解壓縮**。

pipeline 失敗，或沒有執行 `plugin::package` 時，請開啟 `plugin::check` 這個 job，看紀錄的最後幾行。在平台的
Pipelines 頁選擇那一筆的「**執行詳情**」，也看得到同一份紀錄。

- `plugin.yaml::$: Additional properties are not allowed ('versoin' was unexpected)`：欄位名稱打錯了，括號裡就是打錯的字。
  同時少了必填的欄位時，會再列出 `'version' is a required property`。
  `plugin.yaml::` 後面是錯誤的位置：`$` 是整個檔案，`$.reports[0]` 是第一份報告，`$.reports[1]` 是第二份。
- 下載不到映像，或 `pip install` 失敗：站台可能不能連外網，請看[不能連外網的站台](#不能連外網的站台)。

修正 `plugin.yaml` 後再 commit 一次，pipeline 會重新執行。

`plugin::check` 只檢查 `plugin.yaml` 的格式。裡面的名稱和 `ci/scan.yml` 是否一致，要到上傳時才會檢查。

> macOS 的 Safari 下載後會自動解壓縮。請改用其他瀏覽器，或在 Safari 的「設定 > 一般」取消勾選
> 「下載後打開『安全的』檔案」，再下載一次。

### 安裝

這一段由系統管理員操作。

1. 開啟「**系統設定 > 外掛管理**」，選擇「**上傳外掛包**」，選取 zip 檔，再選擇「**上傳**」。
2. 畫面會列出外掛的內容，包含 CI 檔全文。看過後選擇「**核准並安裝**」。出現「**確認操作**」視窗時，
   有要求密碼就輸入，再選擇「**驗證並執行**」。
3. 外掛裝好後是停用的。在清單中開啟它的開關。

### 執行掃描，看報告

外掛裝好後，每個專案都能使用。這裡直接用外掛自己的專案來試，因為它的檔案裡就有 `TODO` 這個字。

1. 回到您的專案，開啟「**CI/CD > Pipelines**」，選擇「**Pipeline 設定**」。
2. 選擇分支，打開「**TODO scan**」的開關。清單裡沒有的話，請等幾分鐘再重新整理：平台要先把外掛的 job 放到 GitLab。
3. 選擇「**儲存並執行**」並確認。
4. 等新的 pipeline 完成，再開啟「**測試紀錄 > TODO 掃描**」。沒有看到時，請重新整理網頁。

   「TODO scan」與「TODO 掃描」是同一個外掛：前者是 `ci` 的 `title`，只能寫一種語言；後者是最上面的 `title`，可以依語言顯示。
5. 清單會有一筆紀錄，選擇那一列的報告按鈕。

您會看到一張表，列出每個 `TODO` 與 `FIXME` 在哪個檔案的第幾行。選擇位置，會開啟 GitLab 的那一行。

第一個外掛完成了。

## 2. 改成自己的掃描工具

接下來把掃描換成 [Bandit](https://bandit.readthedocs.io/)，它會找出 Python 程式裡常見的安全問題。其他工具的做法相同。

### 原理

- `ci/scan.yml` 的 job 執行工具，把結果寫成一個 JSON 檔。
- `plugin.yaml` 的 `reports` 告訴平台檔名，以及 JSON 裡哪些欄位要顯示成表格。

### 在瀏覽器修改檔案

1. 在「**專案列表**」選擇您的專案那一列的 GitLab 圖示，再選擇開啟的按鈕，就會開啟 GitLab 的專案首頁。
2. 選擇要改的檔案，再選擇 **Edit > Edit single file**。
3. 改完選擇 **Commit changes**。每次 commit 都會執行一次 pipeline。

要新增檔案時，在專案首頁的檔案清單上方選擇 **＋ > New file**，檔名可以包含目錄，例如 `.jobs/try.gitlab-ci.yml`。要刪除
檔案時，開啟該檔案，再選擇右上角的 **⋮ > Delete**。

要一次改好幾個檔案，請選擇 **Edit > Web IDE**，改完再一起 commit。您也可以把專案 clone 到電腦上修改；使用
VS Code 並安裝 Red Hat 的 YAML 擴充功能，編輯 `plugin.yaml` 時會提示欄位並標出錯誤。

### 換掉兩個檔案

把 `ci/scan.yml` 的內容全部換成：

```yaml
bandit_scan::scan:
  stage: scan
  image: python:3.14-slim
  allow_failure: true
  script:
    - pip install --quiet --root-user-action=ignore bandit
    - bandit --recursive . --format json --output bandit-report.json --exit-zero
  artifacts:
    paths: [bandit-report.json]
  rules:
    # tag 的 pipeline 沒有分支，不要掃描
    - if: $CI_COMMIT_BRANCH == null
      when: never
    - if: $CI_COMMIT_BRANCH =~ $III_BANDIT_SCAN
```

把 `plugin.yaml` 的內容全部換成：

```yaml
# yaml-language-server: $schema=docs/plugin.schema.json
api_version: v1
name: bandit_scan
version: 1.0.0
title: { en: Python security scan, zh-TW: Python 安全掃描 }
description: Finds common security issues in Python code with Bandit
author: ""

ci:
  - id: bandit_scan
    file: ci/scan.yml
    title: Python security scan

reports:
  - id: issues
    title: Bandit
    type: sast
    job: bandit_scan::scan
    artifact: bandit-report.json
    view:
      rows: results
      severity: issue_severity
      columns:
        - { title: Severity, path: issue_severity, type: severity }
        - { title: Issue, path: issue_text }
        - { title: Location, path: filename, line: line_number, type: source }
        - { title: More, path: more_info, type: link }
```

再新增一個 `example.py`，讓掃描有東西可以找：

```python
import subprocess

subprocess.call("ls " + input(), shell=True)
```

### 名稱要改的地方

換成其他名稱時，這五個地方要一起改。漏掉其中一個，即使 `plugin::check` 成功，上傳時也會被拒絕。

| 檔案 | 位置 | 這個例子 |
|---|---|---|
| `plugin.yaml` | `name` | `bandit_scan` |
| `plugin.yaml` | `ci` 的 `id` | `bandit_scan`，和 `name` 相同，或 `name` 加底線再加其他字 |
| `plugin.yaml` | `reports` 的 `job` | `bandit_scan::scan`，就是 `ci/scan.yml` 裡 job 的名稱 |
| `ci/scan.yml` | job 的名稱 | `bandit_scan::scan`，開頭必須是 `name` |
| `ci/scan.yml` | `rules` 的變數 | `$III_BANDIT_SCAN`，是 `III_` 加上大寫的 `id` |

### 對應報告的欄位

Bandit 產生的 JSON 像這樣（只列出用到的部分）：

```json
{
  "results": [
    {
      "issue_severity": "HIGH",
      "issue_text": "subprocess call with shell=True identified, security issue.",
      "filename": "./example.py",
      "line_number": 3,
      "more_info": "https://bandit.readthedocs.io/…"
    }
  ]
}
```

範例的 `example.py` 會列出兩筆：第 1 行匯入 `subprocess` 是低，第 3 行就是上面這筆，嚴重度是高。

- `rows` 是清單的位置，這裡是 `results`。清單裡每一筆就是表格的一列。
- `path` 是欄位在一筆資料裡的位置。資料有好幾層時用點連接，例如 `location.file`；清單的第一項是 `0`，例如
  `identifiers.0.name`。
- `type` 有四種：`text`（不寫就是這種）、`severity`（嚴重度）、`link`（網址）、`source`（專案裡的檔案，可以用 `line`
  指定行號）。
- 嚴重度認得 `critical`、`high`、`medium`、`low`、`negligible`、`info`，大小寫都可以，其他的字會顯示為未知。

寫自己的掃描時要注意：

- **找到問題時，job 也要成功結束**，失敗的 job 不會讀取報告。很多工具找到問題會回傳錯誤，請用工具的參數關掉（Bandit 是
  `--exit-zero`），或在指令後面加 `|| true`。
- **每個掃描 job 都要加 `allow_failure: true`**，掃描工具出錯時才不會擋住建置、部署或釋出版本。
- **最外層要是 `{ … }`**，不能直接是清單 `[ … ]`。工具只能輸出清單時，用
  `(printf '{"results":'; cat out.json; printf '}') > report.json` 包一層。
- 指令裡有冒號加空白（`: `）時，YAML 會讀錯，請把整行指令用單引號包起來。
- 報告檔最大 20 MB。
- **其他專案只會拿到 `ci/scan.yml`**，拿不到外掛專案裡的其他檔案。需要的程式請寫在 `script` 裡，或放進映像。
- `stage` 請用 `scan`。`ci/scan.yml` 裡只能有 job，不能有 `variables`、`include`、`stages` 等會影響整個 pipeline 的設定。

### 先在自己的專案試跑

不用每改一次就上傳。把 job 複製到 `.jobs/try.gitlab-ci.yml`，名稱改成 `try`，並刪掉 `rules`：

```yaml
try:
  stage: scan
  image: python:3.14-slim
  allow_failure: true
  script:
    - pip install --quiet --root-user-action=ignore bandit
    - bandit --recursive . --format json --output bandit-report.json --exit-zero
  artifacts:
    paths: [bandit-report.json]
```

每次推送都會執行它，您可以在 GitLab 看到執行過程，並下載產生的 JSON。確認沒問題後，把修改抄回 `ci/scan.yml`，再刪掉這個檔案。

### 安裝

和第一次一樣：等 pipeline 完成、下載 zip、上傳、核准、開啟開關，再到「**Pipeline 設定**」打開「**Python security scan**」。

換了 `name` 就是另一個外掛，原本的 TODO 掃描還在。不需要時，請系統管理員在「**外掛管理**」移除。

## 3. 加設定

不同專案常常需要不同的設定，例如略過某些目錄。做法是讓 job 讀一個 CI/CD 變數，沒有設定時就用預設值。

把 `ci/scan.yml` 裡執行 Bandit 的那一行換成：

```yaml
    - bandit --recursive . --exclude "${BANDIT_SCAN_EXCLUDE:-./tests}" --format json --output bandit-report.json --exit-zero
```

`${名稱:-預設值}` 的意思是：變數有值就用它，沒有就用預設值。預設會略過 `./tests`。

某個專案要改的時候，由該專案的擁有者在 GitLab 開啟 **Settings > CI/CD > Variables**，新增變數 `BANDIT_SCAN_EXCLUDE`，例如
`./tests,./docs`。其他專案不受影響。GitLab 的兩個預設選項要改：

- **Visibility** 選 **Visible**。**Masked** 是給密碼這類資料用的，而且不接受少於 8 個字的值。
- **Protect variable** 取消勾選。勾選時，只有受保護的分支（例如預設分支）拿得到這個變數；其他分支會用預設值掃描，而且沒有任何提示。

決定變數名稱與說明時：

- 變數名稱請用外掛的名稱開頭，避免和其他工具重複。開頭不能是 `III_`、`CI_`、`GITLAB_` 或 `DEVOPS_`。
- **不要把預設值寫在 job 的 `variables`**。那裡的值會蓋過專案 `.gitlab-ci.yml` 裡的設定，而且不會有任何提示。
- 請在 `plugin.yaml` 的 `description` 寫出有哪些變數可以設定，使用的人才知道。

> `plugin.yaml` 另外有一個 `settings` 欄位，會在「外掛管理」產生全站共用的設定表單。它的值只會交給
> [工作與服務](#我想做什麼)，CI job 拿不到，所以只有 CI job 的外掛不需要它。

## 4. 更新版本

1. 修改後，把 `plugin.yaml` 的 `version` 往上加，例如 `1.0.0` 改成 `1.1.0`。

   | 改了什麼 | 建議 |
   |---|---|
   | 修正錯誤 | `1.0.0` → `1.0.1` |
   | 新增功能，原本的用法不變 | `1.0.0` → `1.1.0` |
   | 使用的人需要跟著調整 | `1.0.0` → `2.0.0` |

2. 推送，等 pipeline 完成後下載新的 zip。
3. 系統管理員用同一個「**上傳外掛包**」上傳。畫面會標示新增、變更與移除的項目。
4. 核准後就換成新版，開關維持原狀，各專案下一次執行 pipeline 就會使用新版。

- 要退回舊版時，上傳舊的 zip 即可，畫面會標示「**降版**」。請保留每一版的 zip，GitLab 過一段時間會刪除 job 的檔案。
- 以前的報告會保留，並維持當時的樣子。
- 不要改 `name`，改了就變成另一個外掛。

### 推送 tag 時也掃描

**平台 0.6.0 起才能使用。** 專案釋出版本時會推送 tag。要讓那個版本有自己的報告，請把下面這段加到 `ci/scan.yml` 的 `rules`
最前面，原有的規則保留，並把變數換成您的外掛的名稱：

```yaml
    - if: $CI_COMMIT_TAG && $III_BANDIT_SCAN =~ /\^/
```

專案只要有任何分支開啟掃描，推送 tag 時就會掃描。平台 0.5 會拒絕有這條規則的外掛包，所以外掛也要給平台 0.5 使用時，請不要加。

### 讓報告顯示更多資訊

**平台 0.6.0 起才能使用。** 平台 0.5 會拒絕有這些內容的外掛包，所以外掛也要給平台 0.5 使用時，請不要寫；不需要支援 0.5 時，
請加上 `min_platform_version: "0.6"`，說明在[下一節](#指定平台版本)。

欄位的 `title` 可以依語言顯示，`en` 必填。以 Bandit 的報告為例：

```yaml
      columns:
        - { title: { en: Severity, zh-TW: 嚴重度 }, path: issue_severity, type: severity }
        - { title: { en: Issue, zh-TW: 問題 }, path: issue_text }
        - { title: { en: Location, zh-TW: 位置 }, path: filename, line: line_number, type: source }
        - { title: { en: More, zh-TW: 說明 }, path: more_info, type: link }
```

`verdict` 說明哪些值是好的、哪些是不好的，平台會標示出來，每個外掛的標示方式都相同。Bandit 沒有這類結果，這裡改用另一種
工具的 JSON 當例子：

```json
{ "gate": "Passed", "files": [{ "name": "app.py", "coverage": 91.5 }] }
```

```yaml
    view:
      rows: files
      verdict: { path: gate, pass: [Passed], fail: [Failed] } # 整份報告的結果，用文字判斷
      columns:
        - { title: { en: File, zh-TW: 檔案 }, path: name }
        - { title: { en: Coverage, zh-TW: 覆蓋率 }, path: coverage, verdict: { pass: { min: 80 } } } # 用數字範圍判斷
```

兩份清單都沒有的文字會照原樣顯示。用範圍判斷時，範圍以外的數字都算不好。

另外還有 `url`（開啟工具裡那份報告的按鈕）與 `fixed_in`（修正問題的版本），請看規格的
[Good or bad](specification.md#good-or-bad) 與它上面的表格（英文）。

### 指定平台版本

**平台 0.6.0 起才能使用。** 這兩行都可以不寫。平台 0.5 不認得，會拒絕有這兩行的外掛包，所以外掛也要給平台 0.5 使用時，請不要寫。

```yaml
min_platform_version: "0.6" # 比這個版本舊的平台不能安裝，並會顯示需要的版本
max_platform_version: "0.9" # 您測試過的最新版本，這裡包含所有 0.9.x；更新的平台仍可安裝，但會提醒
```

引號要保留，否則 YAML 會把 `0.10` 讀成 `0.1`。

## 我想做什麼

這個範本做的是第一種。三種可以放在同一個外掛裡。

| 我想要 | 用 | 需要準備 |
|---|---|---|
| 檢查程式碼，顯示一份報告 | **CI job**（`ci` 與 `reports`） | 只要這個範本 |
| 按一個按鈕，或每天固定時間，執行一件事，例如產生文件 | **工作**（`jobs`） | 自己的容器映像 |
| 專案新增成員、完成報告等事情發生時，自動執行一件事 | **工作**，加上 `events` | 自己的容器映像 |
| 有自己的畫面，或要隨時回應請求、保存資料 | **服務**（`service`） | 自己的容器映像，內含一個 HTTP 伺服器 |

選擇時從上往下看，能用 CI job 就用 CI job。工作執行完就結束；服務會一直執行，也一直佔用主機的記憶體。

要做工作或服務時，可以參考[筆記本範例](https://github.com/iiidevops-v3-templates/plugin-template/blob/notebook-example/README.zh-TW.md)，
裡面有可以一起運作的服務、頁面、資料庫、事件與工作。只做 CI 掃描的外掛用不到。

`plugin.yaml` 的所有欄位，以及工作與服務能從平台拿到什麼，請看[完整規格](specification.md)（英文）。

### 工作與服務要先確認的事

- **站台要有啟用外掛的容器服務。** 沒有的話可以安裝，但不能啟用，請主機管理者設定。
- **映像要先推送到映像庫**，並且用 digest 指定，也就是 `@sha256:` 開頭的那一串，不能用標籤。`docker push` 完成時會顯示它。
- **平台下載映像時預設不登入。** 映像庫需要登入時（包含平台自己的 GitLab 映像庫裡不公開的專案），要請主機管理者先設定登入資料，
  否則外掛會因為下載不到映像而無法啟動。
- 專案要先允許外掛存取：由專案擁有者或系統管理員在專案的「**編輯 > 外掛**」打開開關。

### 工作

把下面這段加到 `plugin.yaml`，就會多一個每天執行、也能手動執行的工作：

```yaml
jobs:
  - id: export
    title: { en: Export the issues, zh-TW: 匯出議題 }
    image: registry.example.com/acme/export@sha256:0000000000000000000000000000000000000000000000000000000000000000
    timeout: 600 # 秒
    memory: 256Mi
    schedule: 0 18 * * * # 分 時 日 月 星期，時間是 UTC：這是台灣時間凌晨 2 點
    manual:
      access: project_member # 專案成員都能執行；只給擁有者與系統管理員時寫 project_manager
```

- 平台會為每個開啟這個外掛的專案各執行一次，實際開始時間最多會比設定的晚一小時。
- 容器會拿到環境變數 `DEVOPS_API`（平台的網址）與 `DEVOPS_PLUGIN_TOKEN`（這次執行的權杖）。呼叫平台時，把權杖放在
  `Authorization: Bearer …`。
- `GET $DEVOPS_API/v3/plugins/job/input` 會回傳是哪個專案、表單填了什麼，以及 `settings` 的值，都在 `data` 裡。
- 要留下檔案，用 `PUT $DEVOPS_API/v3/plugins/job/outputs/檔名` 上傳，使用者就能在平台下載。
- 結束碼是 0 表示成功，其他都算失敗。同一件事可能會重做一次，所以重複執行不能造成問題。

### 服務

```yaml
service:
  image: registry.example.com/acme/memo@sha256:0000000000000000000000000000000000000000000000000000000000000000
  port: 8080 # 伺服器在容器裡使用的 port
  health: /health # 準備好之後要回應 200 的路徑
  memory: 256Mi

routes:
  - path: /projects/{project_id}/** # 哪些請求可以進來，沒有列出的都會被拒絕
    access: project_member
    project_param: project_id
```

- 平台會把 `/v3/ext/外掛名稱/…` 的請求轉給服務。
- 除了 `/health`，每個請求都要檢查標頭 `X-DevOps-Plugin-Key` 是否等於環境變數 `DEVOPS_PLUGIN_REQUEST_KEY`，不同就拒絕。
- 容器停止後，裡面的檔案會消失。要保存資料，請在 `plugin.yaml` 加上 `database: true`，平台會準備一個 PostgreSQL 資料庫，
  連線網址在環境變數 `DEVOPS_PLUGIN_DATABASE_URL`。
- 要在專案的選單加上自己的頁面，請用 `ui`，並把網頁放在 `ui/` 目錄。記得也在 `.jobs/package.gitlab-ci.yml` 的 `paths`
  加上 `ui/`，否則不會打包進去。

<!-- 平台會連到這個標題，請不要修改文字。 -->

## 上傳被拒絕時

上傳的視窗會逐條列出檔案、欄位與原因。常見的有：

| 訊息 | 處理方式 |
|---|---|
| `plugin.yaml` `is not in the package` | zip 裡多了一層目錄，或解壓縮後又重新壓縮。請直接上傳從 GitLab 下載的 zip |
| `job names must start with …` | job 的名稱沒有用外掛的 `name` 開頭，請看[名稱要改的地方](#名稱要改的地方) |
| `every rule must be "when: never" or have an "if" …` | `rules` 沒有寫，或 `III_` 後面的名稱不對 |
| `… is not a job of this package` | `reports` 的 `job` 和 `ci/scan.yml` 裡的名稱不同 |
| `not allowed at the top level` | `ci/scan.yml` 有 `variables`、`include` 之類的全域設定，請移到 job 裡 |
| 外掛需要較新的平台版本 | 請系統管理員更新平台，或另外提供支援舊平台的版本 |
| `Extra inputs are not permitted` | 欄位名稱打錯，或這個版本的平台還沒有這個欄位 |

外掛裝好了但沒有看到報告：

| 狀況 | 檢查 |
|---|---|
| Pipeline 設定裡沒有開關 | 外掛是否已啟用。剛啟用時請等幾分鐘 |
| pipeline 裡沒有掃描的 job | 執行的分支是否就是打開開關的分支 |
| 報告顯示失敗 | 在 GitLab 看 job 的紀錄。job 必須成功結束 |
| 報告顯示沒有報告檔 | `artifact`、job 寫出的檔名，以及 job 的 `artifacts` 三處是否相同 |

## 不能連外網的站台

- **範本**：第一次安裝時，由離線安裝檔帶進平台，之後就能在建立專案時選用，這份教學也會一起帶進專案。平台的範本同步需要連
  GitHub，離線站台不能用；升級也不會加入或更新範本。選單裡沒有 **Plugin Template** 時，請在能連外網的電腦下載這個範本，
  再把檔案放進一個新專案。
- **檢查**：`plugin::check` 要從外網下載工具。請把 `.jobs/package.gitlab-ci.yml` 裡的 `plugin::check` 整段刪掉，其他不用改。
  平台在上傳時會再檢查一次，不會因此漏掉錯誤。
- **打包**：`plugin::package` 使用站台預設的映像，不用另外準備。
- **TODO 掃描**：使用 `alpine` 映像，也就是 `alpine:latest`。請主機管理者先把它放到執行 CI job 的主機。
- **您的掃描工具**：job 執行時才安裝的工具（例如 `pip install`）不能用。請把工具做進映像，再請主機管理者把映像放到
  執行 CI job 的主機，或放到內部的映像庫。
- **筆記本範例**：不在您的專案裡，請在能連外網的電腦下載：
  <https://github.com/iiidevops-v3-templates/plugin-template/tree/notebook-example>。
