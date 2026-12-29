# Tutorial: make a plugin

[繁體中文](tutorial.zh-TW.md)

For people who have never written a plugin. You first install the template as it is and see its report, then turn it into
a scan with a tool of your own.

1. [Your first plugin](#1-your-first-plugin)
2. [Use your own scanner](#2-use-your-own-scanner)
3. [Add a setting](#3-add-a-setting)
4. [Release a new version](#4-release-a-new-version)

There is also [What do you want to do?](#what-do-you-want-to-do),
[When the upload is refused](#when-the-upload-is-refused) and
[A site without internet access](#a-site-without-internet-access).

**Before you start, you need:**

- An account on the platform that may add projects (a project manager or a system administrator).
- A system administrator who uploads and approves the plugin for you. If you are one, you can do it yourself.

Three words to know:

| Word | Meaning |
|---|---|
| Pipeline | A series of tasks that GitLab runs by itself after each push |
| Job | One of those tasks. It runs commands in a container |
| Plugin package | The zip file that is uploaded to the platform, with `plugin.yaml` and the files that it uses |

## 1. Your first plugin

### Create the project

1. On the platform, open **Project List** and select **Add Project**.
2. Fill in the ID, the name and the dates.
3. Under **Development Template**, choose **Public**, then **Plugin Template**. If it is not there, ask a system
   administrator to sync the templates at **System Settings > Platform Settings > Project Templates**. Leave **Version**
   empty.
4. Select **Confirm** and wait until the project is there.

### Download the package

1. Select the new project in the sidebar and open **CI/CD > Pipelines**. There is one pipeline, which ran by itself when
   the project was created. Wait until it has succeeded, usually one to three minutes.

   If the list is empty, [change a file](#change-files-in-the-browser) first: for example, put your name in `author` in
   `plugin.yaml`.
2. Select the commit number next to the branch, such as `1a2b3c4d`. It opens the commit in GitLab, in a new tab. If GitLab
   asks you to sign in, select **Keycloak**: it uses your account on the platform.
3. On the page of the commit, select **Pipeline #…**, then the job `plugin::package`.
4. On the right, under **Job artifacts**, select **Download**.

You get a zip file with the name of your project. This is the plugin package: **do not unpack it**.

If the pipeline failed, or `plugin::package` did not run, open the job `plugin::check` and read the last lines of its log.
You can also read it on the platform: select **Execution Details** in the row of the pipeline.

- `plugin.yaml::$: Additional properties are not allowed ('versoin' was unexpected)`: a field's name is misspelled, the one in
  the brackets. If a required field is missing because of that, there is also `'version' is a required property`.
  What follows `plugin.yaml::` is the place: `$` is the file itself, and `$.reports[0]` is the first report, `$.reports[1]`
  the second.
- The image cannot be pulled, or `pip install` fails: the site may have no internet access, see
  [A site without internet access](#a-site-without-internet-access).

Correct `plugin.yaml` and commit it. The pipeline then runs again.

`plugin::check` only looks at the format of `plugin.yaml`. Whether the names in it match those in `ci/scan.yml` is checked at
the upload.

> Safari on macOS unpacks downloads by itself. Use another browser, or clear **Open "safe" files after downloading** in
> Safari's **Settings > General** and download it again.

### Install it

This part is for the system administrator.

1. Open **System Settings > Plugins**, select **Upload Plugin Package**, choose the zip file and select **Upload**.
2. The dialog shows what is in the plugin, with the full CI files. Look through it and select **Approve and Install**. If
   **Confirm operation** opens, enter your password if it asks for it, and select **Verify and run**.
3. A new plugin is switched off. Turn on its switch in the list.

### Run the scan and see the report

Every project can use the plugin now. Try it on the plugin's own project, as its files have the word `TODO` in them.

1. Go back to your project, open **CI/CD > Pipelines** and select **Pipeline Settings**.
2. Choose the branch and turn on **TODO scan**. If it is not in the list, wait a few minutes and reload the page: the
   platform first has to put the plugin's job into GitLab.
3. Select **Save and run** and confirm.
4. When the new pipeline has finished, open **Testing Plugins > TODO scan**. If it is not there, reload the page.
5. There is one entry. Select the report button in its row.

You see a table with the file and line of every `TODO` and `FIXME`. Select a location to open that line in GitLab.

Your first plugin is done.

## 2. Use your own scanner

Now replace the scan with [Bandit](https://bandit.readthedocs.io/), which finds common security issues in Python code.
Other tools work in the same way.

### How it works

- The job in `ci/scan.yml` runs the tool and writes its result to a JSON file.
- `reports` in `plugin.yaml` tells the platform the name of that file, and which of its fields to show in a table.

### Change files in the browser

1. In **Project List**, select the GitLab icon in the row of your project, then the button that opens it. The project's page
   opens in GitLab.
2. Select the file, then **Edit > Edit single file**.
3. Select **Commit changes** when you are done. Every commit runs a pipeline.

To add a file, select **＋ > New file** above the list of files on the project's page. The name can have directories in it,
such as `.jobs/try.gitlab-ci.yml`. To delete a file, open it and select **⋮ > Delete** at the top right.

To change several files at once, select **Edit > Web IDE** and commit them together. You can also clone the project to your
computer. Visual Studio Code with Red Hat's YAML extension then suggests the fields of `plugin.yaml` and marks mistakes.

### Replace two files

Replace all of `ci/scan.yml` with:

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
    # A pipeline for a tag has no branch: do not scan there
    - if: $CI_COMMIT_BRANCH == null
      when: never
    - if: $CI_COMMIT_BRANCH =~ $III_BANDIT_SCAN
```

Replace all of `plugin.yaml` with:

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

Then add a file `example.py`, so that the scan has something to find:

```python
import subprocess

subprocess.call("ls " + input(), shell=True)
```

### Where the name is used

With another name, change all five places. If you miss one, the upload is refused, even when
`plugin::check` succeeded.

| File | Place | In this example |
|---|---|---|
| `plugin.yaml` | `name` | `bandit_scan` |
| `plugin.yaml` | `id` in `ci` | `bandit_scan`: the same as `name`, or `name`, an underscore and more |
| `plugin.yaml` | `job` in `reports` | `bandit_scan::scan`: the name of the job in `ci/scan.yml` |
| `ci/scan.yml` | The name of the job | `bandit_scan::scan`: has to begin with `name` |
| `ci/scan.yml` | The variable in `rules` | `$III_BANDIT_SCAN`: `III_` and the `id` in capitals |

### Match the fields of the report

The JSON of Bandit looks like this (only the parts that are used):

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

For `example.py` there are two entries: line 1, which imports `subprocess`, is low, and line 3, the one above, is high.

- `rows` is where the list is, here `results`. Each item of it is a row of the table.
- `path` is where a value is in an item. Join levels with dots, such as `location.file`. The first item of a list is `0`,
  such as `identifiers.0.name`.
- `type` is one of `text` (when you leave it out), `severity`, `link` (a URL) and `source` (a file in the project; `line`
  gives its line number).
- The severities are `critical`, `high`, `medium`, `low`, `negligible` and `info`, in small or capital letters. Any other
  word is shown as unknown.

When you write a scan of your own:

- **The job has to succeed even when it finds something.** The report of a failed job is not read. Many tools end with an
  error when they find something: turn that off with an option of the tool (`--exit-zero` for Bandit), or add `|| true` to
  the command.
- **Give every scan job `allow_failure: true`**, so that a tool that goes wrong does not hold up the build, the deployment or a
  release.
- **The outermost part has to be `{ … }`**, not a list `[ … ]`. If your tool can only write a list, wrap it:
  `(printf '{"results":'; cat out.json; printf '}') > report.json`.
- YAML misreads a command that has a colon followed by a space (`: `). Put single quotes around the whole command.
- The report file can be 20 MB.
- **Other projects only get `ci/scan.yml`**, not the other files of your plugin's project. Write what the job needs in
  `script`, or put it into the image.
- Use `scan` as the `stage`. Only jobs are allowed in `ci/scan.yml`: no `variables`, `include`, `stages` or anything else
  that is for the whole pipeline.

### Try it in your own project first

You do not have to upload every change. Copy the job to `.jobs/try.gitlab-ci.yml`, name it `try`, and leave out `rules`:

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

It runs at every push. In GitLab you can see what it does and download the JSON. When it works, copy your changes back to
`ci/scan.yml` and delete this file.

### Install it

As the first time: wait for the pipeline, download the zip file, upload it, approve it, turn on its switch, and turn on
**Python security scan** in **Pipeline Settings**.

A plugin with another `name` is another plugin: the TODO scan is still there. When nobody needs it any more, ask the system
administrator to remove it at **System Settings > Plugins**.

## 3. Add a setting

Projects often need something different, such as directories to leave out. Let the job read a CI/CD variable, with a default
for projects that do not set it.

Replace the line in `ci/scan.yml` that runs Bandit with:

```yaml
    - bandit --recursive . --exclude "${BANDIT_SCAN_EXCLUDE:-./tests}" --format json --output bandit-report.json --exit-zero
```

`${NAME:-default}` means: the value of the variable if it has one, else the default. Here `./tests` is left out by default.

To change it for a project, its owner opens **Settings > CI/CD > Variables** in GitLab and adds the variable
`BANDIT_SCAN_EXCLUDE`, for example with `./tests,./docs`. Other projects stay as they are. Change two of GitLab's defaults:

- **Visibility**: choose **Visible**. **Masked** is for secrets, and refuses values with fewer than 8 characters.
- **Protect variable**: clear it. Otherwise only protected branches, such as the default branch, get the variable. On any
  other branch the scan uses the default value, and nothing tells you so.

When you name and describe such a variable:

- Begin the variable's name with that of your plugin, so that it does not clash with other tools. It must not begin with
  `III_`, `CI_`, `GITLAB_` or `DEVOPS_`.
- **Do not put the default into the job's `variables`.** It would win over what a project sets in its `.gitlab-ci.yml`,
  without a word.
- Say in the `description` in `plugin.yaml` which variables there are, or nobody will know.

> `plugin.yaml` also has a field `settings`, which makes a form on the Plugins page with values for the whole site. Only
> [jobs of the platform and services](#what-do-you-want-to-do) get those values. CI jobs do not, so a plugin that has only
> CI jobs does not need it.

## 4. Release a new version

1. After your changes, raise `version` in `plugin.yaml`, for example from `1.0.0` to `1.1.0`.

   | What changed | Suggestion |
   |---|---|
   | Something was fixed | `1.0.0` → `1.0.1` |
   | Something is new, and all else works as before | `1.0.0` → `1.1.0` |
   | People have to change something on their side | `1.0.0` → `2.0.0` |

2. Push, wait for the pipeline and download the new zip file.
3. The system administrator uploads it with the same **Upload Plugin Package**. The dialog marks what was added, changed and
   removed.
4. Once approved, the new version is in use. Its switch stays as it was, and each project uses the new version from its next
   pipeline on.

- To go back, upload the older zip file. The dialog marks it as a **Downgrade**. Keep the zip file of every version: GitLab
  deletes the files of a job after some time.
- Earlier reports stay, and look as they did.
- Do not change `name`, or it is another plugin.

### Also scan when a tag is pushed

**Only for platform 0.6.0 and later.** Releasing a version in a project pushes a tag. To have a report of just that version,
put this at the top of `rules` in `ci/scan.yml`, above what is there, with the variable of your own plugin:

```yaml
    - if: $CI_COMMIT_TAG && $III_BANDIT_SCAN =~ /\^/
```

A tag is then scanned if the project has the scan on for any branch. Platform 0.5 refuses a package with this rule, so leave
it out if people with platform 0.5 use your plugin too.

### Say more in the report

**Only for platform 0.6.0 and later.** Platform 0.5 refuses a package with any of this, so leave it out if people with
platform 0.5 use your plugin too. Otherwise add `min_platform_version: "0.6"`, see
[below](#name-the-versions-of-the-platform).

The `title` of a column can be one per language, `en` is required. For the Bandit report:

```yaml
      columns:
        - { title: { en: Severity, zh-TW: 嚴重度 }, path: issue_severity, type: severity }
        - { title: { en: Issue, zh-TW: 問題 }, path: issue_text }
        - { title: { en: Location, zh-TW: 位置 }, path: filename, line: line_number, type: source }
        - { title: { en: More, zh-TW: 說明 }, path: more_info, type: link }
```

`verdict` says which values are good and which are bad. The platform then marks them, the same way for every plugin. Bandit
has nothing like that, so take a tool that writes this:

```json
{ "gate": "Passed", "files": [{ "name": "app.py", "coverage": 91.5 }] }
```

```yaml
    view:
      rows: files
      verdict: { path: gate, pass: [Passed], fail: [Failed] } # of the whole report, by words
      columns:
        - { title: { en: File, zh-TW: 檔案 }, path: name }
        - { title: { en: Coverage, zh-TW: 覆蓋率 }, path: coverage, verdict: { pass: { min: 80 } } } # by a range of numbers
```

A word that is in neither list is shown as it is. With a range, every number outside it is bad.

Also new are `url`, for a button to the report in the tool, and `fixed_in`, for the version that fixes an issue. See
[Good or bad](specification.md#good-or-bad) and the table above it in the specification.

### Name the versions of the platform

**Only for platform 0.6.0 and later.** Both lines are optional. Platform 0.5 does not know them and refuses a package that
has them, so leave them out if people with platform 0.5 use your plugin too.

```yaml
min_platform_version: "0.6" # an older platform refuses the package and tells the version it needs
max_platform_version: "0.9" # the newest one you tested, here each 0.9.x; a newer one installs it, with a note
```

Keep the quotes: without them YAML reads `0.10` as `0.1`.

## What do you want to do?

This template is the first kind. One plugin can have all three.

| I want to | Use | You need |
|---|---|---|
| Check code and show a report | A **CI job** (`ci` and `reports`) | Only this template |
| Do something at the press of a button or at a time of day, such as making documents | A **job of the platform** (`jobs`) | A container image of your own |
| Do something when a member is added, a report is done and so on | A **job of the platform** with `events` | A container image of your own |
| Have pages of your own, answer requests at any time, or keep data | A **service** (`service`) | A container image of your own, with an HTTP server in it |

Read the table from the top, and use a CI job if it can do what you want. A job of the platform ends when its work is done.
A service runs all the time, and takes memory of the host all the time.

For a job or a service, look at the [notebook example](https://github.com/iiidevops-v3-templates/plugin-template/tree/notebook-example)
too. It has a service, a page, a database, events and jobs that work together. A plugin that only scans in CI does not need it.

Every field of `plugin.yaml`, and all that a job or a service gets from the platform, is in the
[specification](specification.md).

### Before you make a job of the platform or a service

- **The site has to run the container service for plugins.** Without it the plugin can be installed but not enabled. Ask the
  administrator of the host.
- **Push the image to a registry first**, and name it by its digest, the part that begins with `@sha256:`, not by a tag.
  `docker push` shows the digest at its end.
- **The platform pulls images without signing in.** If the registry needs a sign-in, as the platform's own GitLab registry
  does for projects that are not public, the administrator of the host has to set up the login first. Otherwise the plugin
  cannot start, because its image cannot be pulled.
- Each project has to let the plugin in: its owner or a system administrator turns on the switch in the project's
  **Edit > Plugins**.

### A job of the platform

With this in `plugin.yaml`, the plugin also has a job that runs every day and that people can start:

```yaml
jobs:
  - id: export
    title: { en: Export the issues, zh-TW: 匯出議題 }
    image: registry.example.com/acme/export@sha256:0000000000000000000000000000000000000000000000000000000000000000
    timeout: 600 # seconds
    memory: 256Mi
    schedule: 0 18 * * * # minute, hour, day, month, weekday; in UTC
    manual:
      access: project_member # every member of the project; project_manager is only its owner and system administrators
```

- The platform runs it once for each project that lets the plugin in, up to an hour after the time you set.
- The container has the environment variables `DEVOPS_API`, the address of the platform, and `DEVOPS_PLUGIN_TOKEN`, a token
  for this run. Send the token with your requests as `Authorization: Bearer …`.
- `GET $DEVOPS_API/v3/plugins/job/input` says which project it is, what was filled in the form, and the values of
  `settings`. All of it is in `data`.
- To keep a file, send it with `PUT $DEVOPS_API/v3/plugins/job/outputs/<file name>`. People can then download it on the
  platform.
- Exit code 0 is a success, any other a failure. The same work may be done a second time, and that must do no harm.

### A service

```yaml
service:
  image: registry.example.com/acme/memo@sha256:0000000000000000000000000000000000000000000000000000000000000000
  port: 8080 # where the server listens in the container
  health: /health # answers 200 once the server is ready
  memory: 256Mi

routes:
  - path: /projects/{project_id}/** # which requests come in; all others are refused
    access: project_member
    project_param: project_id
```

- The platform passes requests to `/v3/ext/<plugin name>/…` on to the service.
- For every request but `/health`, compare the header `X-DevOps-Plugin-Key` with the environment variable
  `DEVOPS_PLUGIN_REQUEST_KEY`, and refuse the request if they differ.
- The files in the container are gone when it stops. To keep data, add `database: true` to `plugin.yaml`. The platform then
  prepares a PostgreSQL database, with its address in the environment variable `DEVOPS_PLUGIN_DATABASE_URL`.
- To add a page of your own to the menu of a project, use `ui` and put the page in the directory `ui/`. Add `ui/` to `paths`
  in `.jobs/package.gitlab-ci.yml` too, or it is not in the zip file.

<!-- The platform links to this heading. Keep its text. -->

## When the upload is refused

The dialog lists every problem with its file, its field and the reason. The common ones:

| Message | What to do |
|---|---|
| `plugin.yaml` `is not in the package` | The files are in a folder inside the zip file, or it was unpacked and packed again. Upload the zip file as GitLab gave it to you |
| `job names must start with …` | The name of the job does not begin with the plugin's `name`, see [Where the name is used](#where-the-name-is-used) |
| `every rule must be "when: never" or have an "if" …` | `rules` is missing, or the name after `III_` is wrong |
| `… is not a job of this package` | The `job` in `reports` is not the name in `ci/scan.yml` |
| `not allowed at the top level` | `ci/scan.yml` has `variables`, `include` or the like for the whole pipeline. Move it into the job |
| The plugin needs a newer version of the platform | Ask the system administrator to update the platform, or offer a version of the plugin for the older one |
| `Extra inputs are not permitted` | A field's name is misspelled, or this version of the platform does not know the field yet |

If the plugin is installed but there is no report:

| What you see | Check |
|---|---|
| No switch in Pipeline Settings | Is the plugin switched on? After switching it on, wait a few minutes |
| No scan job in the pipeline | Did the pipeline run on the branch where you turned the switch on? |
| The report failed | Look at the job's log in GitLab. The job has to succeed |
| The report says that there is no report file | Are `artifact`, the file that the job writes and the `artifacts` of the job all the same? |

## A site without internet access

- **The template** came with the offline installer when the platform was first installed. You can choose it for a new project,
  and this tutorial comes with it. The platform's template sync needs GitHub and does not work here, and an upgrade neither
  adds nor updates templates. If **Plugin Template** is not in the list, download this template on a computer with internet
  access and put its files into a new project.
- **The check**: `plugin::check` downloads its tool from the internet. Delete the whole job `plugin::check` from
  `.jobs/package.gitlab-ci.yml`; nothing else has to change. The platform checks the plugin again at the upload, so no
  mistake slips through.
- **Making the zip file**: `plugin::package` uses the default image of the site. There is nothing to prepare.
- **The TODO scan** uses the image `alpine`, which is `alpine:latest`. Ask the administrator of the host to load it on the host
  that runs the CI jobs first.
- **Your scanner**: a tool that the job installs while it runs, as with `pip install`, does not work. Put it into an image,
  and ask the administrator of the host to load the image on the host that runs the CI jobs, or into an internal registry.
- **The notebook example** is not in your project. Download it on a computer with internet access, from
  <https://github.com/iiidevops-v3-templates/plugin-template/tree/notebook-example>.
