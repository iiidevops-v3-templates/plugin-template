# Plugin specification

Everything a plugin package can have, and what its programs get from the platform. New to this? Start with the
[tutorial](https://github.com/iiidevops-v3-templates/plugin-template/blob/HEAD/docs/tutorial.md). The
[notebook example](https://github.com/iiidevops-v3-templates/plugin-template/tree/notebook-example) is a plugin with a
service, a database, a page, events and jobs.

Platform version: `0.6.0`. What an older platform does not know is marked with the version it came with.

**Addresses.** `/v3/…` is an address of the platform's api. A plugin's service and jobs find it below `DEVOPS_API`; a
browser, an editor or another system at `https://<platform>/prod-api/v3/…`.

## The package

A plugin package is a zip file that a system administrator uploads. Its files are only data: the platform never runs
them itself. What runs is in GitLab CI jobs and in containers.

```
semgrep/
├── plugin.yaml      # must be at the top of the zip, not in a folder
└── ci/scan.yml
```

| Limit | |
|---|---|
| The zip | 100 MB, unless the site has another limit |
| All files, unpacked | 4 times the limit of the zip |
| One file, unpacked | 20 MB; `plugin.yaml` and CI files 256 KB |
| Number of files | 2000 |

Links, encrypted files and paths that leave the package are refused. Programs and large data (models, vulnerability
databases) belong in a container image, not in the package.

### Installing and updating

- **Upload checks.** A refused package is answered with everything that is wrong: the file, the field and a message.
  Besides the format, GitLab's CI lint must accept each CI file, and no other plugin may have the same CI `id`.
- **An administrator approves** each uploaded version, and sees what changed. A first install is disabled, an update
  stays enabled or disabled. An older version can be installed too.
- **Settings.** An enabled package always has every required setting and only values that fit. For an update that needs
  more, the administrator gives the missing ones with the approval.
- **Disabling** keeps everything but the [events](#events) that wait.
- **Removing** takes effect at once. The secrets are deleted, the reports stay. The other settings and the
  [database](#database) are kept for 7 days: an administrator who installs a package of that name again chooses whether
  to use them. Without its data a plugin does not know what it made before.

## `plugin.yaml`

The JSON Schema is at `/v3/plugins/package.schema.json`, without signing in. For completion in an editor, add this first
line:

```yaml
# yaml-language-server: $schema=https://<platform>/prod-api/v3/plugins/package.schema.json
```

| Field | Meaning |
|---|---|
| `api_version` | `v1` |
| `name` | Lowercase letters, digits and single underscores; not `items`, `job`, `packages`, `report` or `summary` |
| `version` | `1.2.3`, optionally with a suffix such as `-rc.1` |
| `title`, `description`, `author` | Shown to people. `title` is one text, or one per language of the ui: `{ en: Memos, zh-TW: 備忘錄 }`, `en` required. `description` can be so too, with at most 200 characters each. A platform before 0.6 refuses a `description` by language |
| `min_platform_version`, `max_platform_version` | Optional, since platform 0.6: which versions of the platform it is for, see [Versions of the platform](#versions-of-the-platform) |
| `ci` | The CI files. An `id` is the plugin's `name`, or starts with it and an underscore |
| `service` | A container that runs while the plugin is enabled, see [Service](#service). A package has at least one of `ci`, `service` and `jobs` |
| `jobs` | Containers that run once and end by themselves, see [Jobs](#jobs) |
| `routes` | Which requests reach the service, see [Routes](#routes); only with a `service` |
| `database` | `true` for a PostgreSQL database of its own, see [Database](#database); only with a `service` |
| `scopes`, `projects` | What the service and the jobs may do, see [Calling the api](#calling-the-api); only with one of them |
| `alerts` | `true`: the service and the jobs may [tell the system administrators](#telling-the-administrators) of trouble; only with one of them |
| `egress` | Hosts outside the platform that the service and the jobs connect to: `api.example.com`, `*.example.com`, with `:port` if needed, or `${settings.<key>}` for a site's own. Shown for the approval, **not enforced**: a container can connect anywhere, so only install plugins you trust. Only with a `service` or `jobs` |
| `ci_variables` | The CI/CD variables that the service and the jobs may set in GitLab, see [CI/CD variables](#cicd-variables); only with one of them |
| `requires` | `platform: [project_ai]`: a project can only switch the plugin on once its default AI setting is on and has a token and a model, which the free OpenCode has not; else it says what is missing. The switch stays when the setting goes later, but no [job](#jobs) starts. With `free_ai: true` the free OpenCode counts too, for a plugin that runs the OpenCode program: its API cannot be called otherwise. Its models may learn from what they are sent, so the platform warns whoever starts a job, and a plugin with a page of its own has to warn there; `free_ai` alone asks for nothing |
| `events` | What the platform tells the service, see [Events](#events); only with a `service`. A job has `events` of its own |
| `reports` | JSON files that the platform reads from the artifacts of the package's CI jobs |
| `ui` | Pages of the plugin's own, see [Pages](#pages) |
| `settings` | What an administrator sets for the whole site, see [Settings](#settings) |

`job` (write `jobs`), unknown fields and YAML aliases are refused.

### Versions of the platform

```yaml
min_platform_version: "0.7"
max_platform_version: "0.9"
```

- Both are optional and independent. Write `"0.7"` or `"0.7.1"`, in quotes: YAML reads `0.10` as the number 0.1.
- `min_platform_version` is the oldest platform that has what the package needs. An older one refuses the package.
- `max_platform_version` is the newest platform that its author tested. `"0.9"` is each 0.9.x. A newer platform only
  warns the administrator, so an update of the platform stops no plugin.
- Of a pre-release or development version of the platform, only the numbers count: 0.7.0-beta.1 is 0.7.0.
- **Platform 0.5.x does not know the two fields and refuses a package that has them.** Leave them out of a package that
  must install there too.

### Service

```yaml
service:
  image: registry.example.com/acme/memo@sha256:…  # always by digest
  port: 8080
  health: /health  # answers 2xx once it can serve
  memory: 512Mi    # 32Mi to 2Gi
```

The site has to run plugin containers, which its administrator sets up in the deploy tool. Where it does not, the
package can be installed, but not enabled. The container is told, as environment variables:

| Variable | |
|---|---|
| `DEVOPS_API` | The platform's internal address |
| `DEVOPS_PLUGIN_NAME` | The plugin's `name` |
| `DEVOPS_PLUGIN_VERSION` | The `version` of the package it was started for. Since platform 0.6 |
| `DEVOPS_PLUGIN_CREDENTIAL` | Buys tokens, see [Calling the api](#calling-the-api) |
| `DEVOPS_PLUGIN_DATABASE_URL` | Only with `database: true`: `postgresql://…`, see [Database](#database) |
| `DEVOPS_PLUGIN_REQUEST_KEY` | Comes with every request from the platform, see [Routes](#routes) |
| `DEVOPS_PLUGIN_SETTINGS` | The [settings](#settings) as JSON, secrets in plain |
| `DEVOPS_PLUGIN_CA` | Only on a site whose certificates are signed by a CA of its own: that CA as PEM. Trust it next to the public ones, for GitLab, SonarQube and whatever else the site runs |

- **The image** is run as it is, without arguments. It is pulled without signing in, unless the site's
  administrator gave the platform a login for the registry. The container gets no capabilities, privileges or volumes,
  only the plugins' network and 1 CPU. What it writes to its files is gone when it ends.
- **The platform's public domains** (its own, GitLab's, Keycloak's, SonarQube's) resolve as they do for the platform's
  containers, also without public DNS. The same holds for [jobs](#jobs).
- **Every update starts a new container**, also with the same image, as the container is told its version. Before
  platform 0.6 only one that changes the image, port, memory, database or settings does.

A container is never changed: a new version, setting or credential starts another one next to it, which takes over once
it is healthy. So two can run at once for a while. One that is not healthy within
10 minutes, or has restarted 5 times, failed:

- **An update** is only approved at first and becomes the installed version when its container is healthy. When it
  fails, the old version stays with its settings, and the new one waits for an approval again. The administrator sees
  the reason and the end of the log. Until it is installed, two containers can run: the tokens that each buys have the
  `scopes` and `projects` of its own version, so the new one can sync everything when it starts. Before platform 0.6
  they have those of the old version until then. What it writes to the platform before it is healthy stays when the
  update fails. `alerts` and `ci_variables` are those of the installed version until then.
- **New settings** are stored at once. When they fail, the container with the old ones goes on. They are tried again
  after 1, 2, 4… minutes, an hour at most, and at once when a setting changes or the plugin is enabled anew.
- **A first start** is tried again every minute.

Disabling and removing end the container; its credential and tokens end at once. Nothing it wrote is kept, but for its
[database](#database).

System administrators can read the end of the container's log and see its memory and CPU. The platform replaces the
plugin's secrets, credential, keys and tokens in it by `***`, but only what it gave the container itself: do not log
anything else that is confidential. They are told when an update or new settings do not start, and when the container
runs out of memory, keeps restarting or is not healthy for 5 minutes.

### Settings

```yaml
settings:
  - key: api_url
    type: string
    description: { en: Where the archive answers, zh-TW: 封存服務的網址 }  # the label in the form; or one text for every language
    placeholder: https://archive.example.com
    required: true
  - { key: api_key, type: password, description: Its key }
  - key: level
    type: select
    description: How much to keep
    default: all
    options: [{ value: all, label: Everything }, { value: releases, label: Only releases }]
```

`type` is `string`, `textarea`, `number`, `boolean`, `password`, `date`, `time`, `datetime`, `select` or `multi_select`;
the last two need `options`. A `password`, or a field with `secret: true`, is a secret: it is stored encrypted, shown as
a mask, and cannot have a `default`. A `key` cannot start with `$`. At most 50.

A platform before 0.6 refuses a `description` by language.

A `number` can have a `minimum` and a `maximum`, both included. A value that was stored before the package declared
the range stays until somebody changes it. A platform before 0.6 refuses a package with these two keys.

The service gets the values in `DEVOPS_PLUGIN_SETTINGS`, a job in `settings` of
[`GET /v3/plugins/job/input`](#what-the-container-gets): an object by `key`, with the `default`, or null, for what
nobody set. A change starts a new container of the service. The jobs in GitLab CI do not get them. For what a person
decides each time, use a job's `inputs`.

### Telling the administrators

With `alerts: true` a service or a job tells the system administrators itself of what they have to look at, in a
notification of the platform, and by email when the site sends any. It cannot choose who gets it. It calls, with a
[token of its own](#calling-the-api) or of a job's run:

- `PUT /v3/plugins/alerts/{key}` with `{"title": "…", "message": "…"}`: plain text, at most 100 characters in one line
  and 1000. `key` is the plugin's own name for the trouble: up to 64 of `a-z`, `0-9`, `_` and `-`. They are told the
  first time; again with the same `key` only changes the stored text, so it can be sent at every check.
- `DELETE /v3/plugins/alerts/{key}` when the trouble is over, or to be sure of it. The next `PUT` is told again.
  Notifications already sent stay.

Both answer 204. A plugin has at most 20 at a time, else 409 `too_many_alerts`. Without `alerts` in the installed
version it is a 403 `alerts_not_declared`. Disabling or removing the plugin deletes them, and so does a version without
`alerts`. The names of the plugin come from the platform, so do not repeat them in the text.

### Database

With `database: true` at the top of `plugin.yaml` the service gets a database on the platform's PostgreSQL. The service
creates and migrates its tables itself when it starts.

- The database and its role are both named `ext_<name>`; if the server has another one of that name, the plugin does not
  start. The role owns that database, cannot connect to another one,
  and is no superuser. The password can change: the container is then started
  anew with the new one.
- **At most 10 connections**, for all containers of the plugin together. With new settings two of them run next to each
  other for a while, so keep the pool at 5 or below.
- Disabling the plugin locks the role and keeps the data.

**An update stops the plugin for a while**, unlike one without a database: the old container ends, PostgreSQL copies the
database, and the new version starts on the original and migrates it. When it is not healthy in time, its database is
dropped, the copy takes its place and the old version starts again. The copy also needs space: an update is refused,
with the old version still running, unless twice the size of the database (and of the copy to restore, if one was
chosen) and 1 GiB are free. A plugin that was disabled when it was updated gets its copy when it is enabled; if that
fails it has its data back and is disabled again.

**The old container ends only once the new image is pulled**, by the host or, in a cluster, by a node. An image that
cannot be pulled, or not within 30 minutes, stops nothing: the update waits for an approval again. Whether the program
in the image runs shows only when it is started, as it needs the database for that. Before platform 0.6 the old
container ends first.

The copy of an update that succeeded is kept for 7 days. So is the database of a plugin that was removed: installing a
plugin of that name again starts with an empty one, and an administrator has to say so. To get the data of a copy, an
administrator chooses it in the approval. The data at that moment is copied first, as with every update.

These copies are on the same disk and are no backup against losing it.

### Routes

```yaml
routes:
  - path: /export/**                    # /export and all below it
    access: public
  - path: /projects/{project_id}/memos  # {…} is one segment
    access: project_member
    project_param: project_id           # a {segment} of the path, else a query parameter
  - path: /memos/**
    access: user
```

The platform passes `/v3/ext/<name><path>` on to the service. The first route that matches decides, so the narrower one
comes first; what matches none is a 404. So is a path that another route would match without regard to case and a slash
at the end: many servers take `/Admin/` for `/admin`.

| `access` | Who gets through |
|---|---|
| `user` | Everybody signed in. The service asks the api what they may see |
| `project_member` | Who may view the project, if it switched the plugin on |
| `public` | Everybody, 120 requests a minute per address. The service checks the caller itself |

- **Check `X-DevOps-Plugin-Key`** against `DEVOPS_PLUGIN_REQUEST_KEY` on every request but the health check: other
  plugins' containers can reach yours too. It can change: for about a minute the two then
  differ, until the container is started anew.
- On a `project_member` route, take the project from `X-DevOps-Project-Id`: it is the one that was checked.
- `Authorization` has a token for the user ([Calling the api](#calling-the-api)); on a `public` route there is none. The
  caller's own `Authorization`, cookies, `Origin`, `Referer`, `X-Forwarded-*` and `X-DevOps-*`, and the usual headers of
  GitLab and Cloudflare Access with credentials, are not passed on, nor is any header with an underscore. So an outside
  system sends its secret in a header such as `X-Acme-Token`.
- Of the answer's headers only those about the content, `Retry-After`, `Vary` and a `Location` on the service itself get
  through. A page is shown in a sandbox without scripts; the plugin's own pages belong in the package's `ui/`.
- A path with an empty or `..` segment, a semicolon, or an encoded slash, backslash or percent sign, is refused.
- The most: 50 MB for a request, 1 GB for an answer, 60 seconds without a byte, 50 requests at once. An answer may be a
  stream, such as server-sent events. There is no WebSocket.
- A browser that is signed in needs the header that the platform's pages send on every route, also a `public` one: a
  link opened in it is refused.

### Pages

```yaml
ui:
  - slot: project.tab       # or site.page
    title: { en: Memos, zh-TW: 備忘錄 }  # or one text for every language
    entry: ui/index.html    # in the package
```

The ui lists a `project.tab` in each project that switched the plugin on, or in all with `projects: all`. A `site.page`
is there once, outside of the projects and for everybody signed in; it needs `projects: all`. Its `project` is null, and
its service asks the api which projects the user may see (`GET /projects` with the token for the user).

The ui shows the page in a frame without the user's session: it cannot read the platform's pages, cookies or storage,
nor send requests. It asks the ui to call the plugin's own service, through the ui's `/plugin-sdk/v1.js`.

The page can load scripts, styles, images and fonts from its own `ui/` folder, by relative paths. It has to load the
SDK, and cannot submit a form, open a window or use `alert()`, so handle the click of a button instead:

```html
<script src="/plugin-sdk/v1.js"></script>
<script src="app.js" defer></script>
```

| | |
|---|---|
| `await DevOpsPlugin.fetch(path, init)` | As the browser's `fetch`, with a path that one of the plugin's `routes` lets through: `/projects/${project.id}/memos`. The service gets a token for the user. `body` can be text, a `File` or bytes. Of the request's headers only `Accept`, `Accept-Language`, `Content-Language`, `Content-Type` and `Range` may be set |
| `await DevOpsPlugin.download(path, filename)` | Saves the answer to a `GET` as a file. Only right after a click or a key press |
| `await DevOpsPlugin.getContext()` | `project` (`id`, `identifier`, `name`; null on a `site.page`), `theme` (`light` or `dark`) and `locale` (`en` or `zh-TW`) |
| `DevOpsPlugin.onContext(callback)` | Calls back with the same, now and at every change. Returns a function that stops it |
| `DevOpsPlugin.setHeight(pixels)` | 100 to 10,000. Without it the frame fills the page and scrolls |

Five requests run at once and ten start each second; the others wait.

`/v3/ext/<name>/ui/…` has the files in the package's `ui/`, for everybody and while the plugin is enabled. Do not put
anything secret there.

### Jobs

A job is a container that the platform starts, and that ends by itself: to generate documents, to export
something. A person, a schedule or an event starts it; a job can have any of the three.

```yaml
jobs:
  - id: generate_docs
    title: { en: Generate documentation, zh-TW: 產生文件 }  # or one text for every language
    image: registry.example.com/acme/docs@sha256:…          # always by digest
    timeout: 3600     # seconds, 60 to 86400; 3600 without it
    memory: 2Gi       # 32Mi to 3Gi, 512Mi without it
    retries: 0        # 0 to 3 more attempts after a failure; a run that a person started is never repeated
    schedule: 0 2 * * *                       # in UTC, see "The schedule"
    events: [report.completed]                # each starts a run, see "Events that start a job"
    manual:           # without it nobody can start the job by hand
      access: project_manager   # the project's owner and system administrators; or project_member
      inputs:                   # a list: the form shows them in this order
        - { id: branch, type: branch, title: Branch }   # required: true is not possible next to a schedule or events
        - { id: format, type: select, title: Format, default: pdf, options: [{ value: pdf, title: PDF }] }
```

| Input `type` | Value | |
|---|---|---|
| `text`, `textarea` | A text | 1000 and 20,000 characters at most |
| `select` | The `value` of one of its `options` | |
| `boolean` | `true` or `false` | `false` when neither sent nor a `default` |
| `branch` | A branch of the project's repository | No `default` |
| `project_ai` | The id of an AI token that is enabled for the project, with a model | No `default` |

A package can have 20 jobs, with 30 inputs each. One with jobs alone needs a site that runs plugin containers, as with
a service, and an update of it is in use at once.

A run that no person starts gets the `default` of each input, or null. A `required` input without a `default` is
therefore refused in a job with a `schedule` or `events`; make a second job for that.

Whatever starts a run, the project's `requires` are checked just before. When something is missing, the run ends as
`cancelled` with the reason `requirement_missing` and is not repeated; the plugin stays switched on. A person is told
before it starts.

**An attempt starts from the beginning.** Whatever repeats a job, `retries` or an event that comes twice, starts a new
container that knows nothing of the last one, which may have done part of the work, or all of it. A job must be able to
do its work again without harm: look for what is there already, such as the branch or the merge request of last time.

#### The schedule

Five fields: minute, hour, day of month, month and day of week (0 to 6, 0 is Sunday); each `*`, a number, a range `1-5`,
a step `*/2` or `1-5/2`, or several with commas. No names, and no `7`. The minute has to be one number, so a job starts
once an hour at most. As usual with cron, when both the day of month and the day of week are set, either one is enough;
both have to fit if one of them begins with `*/`.

- The job runs once **for each project** that switched the plugin on; with `projects: all` for every project whose
  creation is finished. Not for a disabled project: it goes on with the next time once it is enabled again. (Events
  of a disabled project do start jobs.)
- Not all at the same moment: each project starts up to an hour after the scheduled time, always by the same delay,
  which comes from its id.
- If the job is still queued or running in that project, whoever started it, this time is left out. It is in the list of
  runs as `cancelled` with the reason `overlap`.
- What was missed while the platform did not run is made up for only within 30 minutes; the same goes for a repeated
  attempt. Older ones are left out, without a run in the list. What was missed while the plugin was disabled or switched
  off, or the project disabled, is not made up for. But a run that failed before the project was disabled is still
  tried again, if the project is enabled within those 30 minutes.
- Each time and attempt has one run.
- After a failure it is tried again up to `retries` times, 1, 5 and 15 minutes later, each as a run of its own with
  `attempt` one higher. Not when it was cancelled, or the plugin was disabled or switched off in the project; nor once
  the job's next time came.
- The project's owner is told once a failure is not tried again: after the last attempt, or when the next time took the
  place of the attempts that were left. For each job and project only the first failure is told, until a run of the
  schedule was a success or the plugin was enabled anew. Nobody is told of a run that was cancelled or left out.

#### Events that start a job

The types and conditions are those of a service, see [Events](#events). Each event starts a run, which gets it as
`event` of `GET /v3/plugins/job/input`, with the content that a service gets. The service and each job of a plugin can
subscribe to the same event; each gets it, and none waits for another.

- An event waits while the job is queued or runs in its project, also when a person or the schedule started it. It is
  never lost to that.
- For each job, the events of one project come one after the other, and so do those of users. An event is delivered when
  its run is a success; until then, or until it is given up, the later ones wait. So a job that takes long, or is tried
  again, holds up the events of its project.
- After a failure it is tried again up to `retries` times, 1, 5 and 15 minutes later, each as a run of its own with
  `attempt` one higher. Then it is given up, and the administrators are told. They can send it
  again; `attempt` counts on, and the `retries` start anew.
- A run that was cancelled or lacked what the project needs is not repeated, and nobody is told. The event counts as
  given up and can be sent again.
- For `project.deleted` and the events of users the run has **no project**: `project` is null and its token reaches
  none. It can get its input, store files, and call what needs no project and is in its scopes. Of several deleted
  projects the runs can overlap.
- **Nobody can look at a run without a project**, an administrator neither: neither its log nor its files.
  What is known of a failed one is in the `error` of the event. Have such a job send what must be kept elsewhere.
- Events of a project that was deleted meanwhile are dropped, except `project.deleted` itself.
- **The same event can still come twice**: a job that had done its work and then failed is tried again.

#### What the container gets

The image is run as it is, without arguments. Its environment has nothing that is secret but the token:

| Variable | |
|---|---|
| `DEVOPS_API` | The platform's internal address |
| `DEVOPS_PLUGIN_TOKEN` | The token of this run, as `Authorization: Bearer …` |
| `DEVOPS_JOB_RUN_ID` | The id of the run |

| Request, with that token | |
|---|---|
| `GET /v3/plugins/job/input` | `project` (`id`, `identifier`, `name`, `description`, `repo_id`), `inputs` with every declared one, `settings` with the secrets in plain, `event` (null if none started it), `job`, `trigger` (`manual`, `schedule` or `event`), `attempt`, `run_id` |
| `POST /v3/plugins/job/repository` | A GitLab token to clone the project's repository, or push to it: [below](#the-projects-repository) |
| `PUT /v3/plugins/job/outputs/{filename}` | The body is a file to keep; the same name replaces it. 20 MB each, 20 files and 100 MB in a run |
| `PUT /v3/plugins/job/links` | `[{"title": "Merge request", "url": "https://…"}]`, 10 at most, in place of all before: the run's page links to them |

A link has a plain text of 100 characters at most as its title, and leads into the GitLab project of the run's project:
the address starts with the `git_url` of the project (422 otherwise). 409 `no_project` for a run of no project.

The name of a file has letters, digits (of any language), spaces and `. _ - ( )`, 150 characters at most. It begins with
a letter, a digit or `_`, and ends with one of these or `)`. In the URL it is percent-encoded. Anything else the
container wrote is gone when it ends.

Exit code 0 is a success. The limits are those of a service: no capabilities or privileges, no volumes, only the
plugins' network, 1 CPU, and 10 GiB of disk.

#### The token of a run

It works until the run is over, cancelled or timed out, only for the project of the run, also with `projects: all`, and
has the scopes that were approved for the version that runs. It stands for the plugin alone: endpoints that need a user
refuse it. Disabling or removing the plugin, or switching it off in the project, ends it at once.

One thing is not of a project: with `user:read`, the run of a plugin that has `projects: all` can read all users, as
the plugin's service can.

#### The project's repository

With the scope `repo:read` a run can clone the repository of its project, with `repo:write` push to it too.
`POST /v3/plugins/job/repository` with `{"access": "read"}` or `{"access": "write"}` answers, with `no-store`:

| Field | |
|---|---|
| `url` | To clone and push with HTTP, without credentials |
| `username`, `token` | The credentials |
| `access` | `read` or `write`, as asked for |
| `expires_at` | The latest end of the run. The token is revoked when the run is over |
| `ca_certificate` | The CA of the site as PEM; null where GitLab has a public certificate |
| `commit` | `author_name`, `author_email` and `trailers` to commit with: the plugin and its version, the job and run, what started it and, if a person did, their username |

- Only a running job gets one: not a service, neither with its own token nor with a user's (403 `jobs_only`). Only for
  the project of the run; there is nothing to name another one with. 403 `plugin_insufficient_scope` without the scope.
- It is a GitLab project access token: `read` has `read_repository` as Reporter, `write` has `write_repository` as
  Developer. It opens neither GitLab's API nor another project. Protected branches and tags stay protected: where
  Developers may not push, GitLab refuses the push. Write the reason to the log and end with an error, or push a branch
  of your own.
- The same token comes each time, while the run goes on. While GitLab is asked for it, another request gets 409
  `repo_token_pending`. 502 `repo_token_failed` says that GitLab refused or does not answer: try again after 30 seconds,
  5 times at most in a run (then 409 `repo_token_attempts`). 409 `repo_token_lost`: only another run helps.
- Each answer is in the platform's audit log. The job's log shows `***` in place of the token.

The token must not be in the clone URL, which git writes to `.git/config`, or in the arguments of a program, which other
processes can read. This gives it to git through the environment, only for the site's GitLab, and works as any user and
with a read-only root file system; it needs `curl`, `jq` and git 2.31. `/dev/shm` has 64 MB, so for a larger repository
set `TMPDIR` to a directory that the image's user can write to:

```sh
set -eu
umask 077
dir=$(mktemp -d "${TMPDIR:-/dev/shm}/repo.XXXXXX")  # /dev/shm can always be written to, and is in memory
printf 'Authorization: Bearer %s' "$DEVOPS_PLUGIN_TOKEN" > "$dir/header"
curl -sS --fail-with-body -H "@$dir/header" -H 'Content-Type: application/json' -d '{"access": "write"}' \
  -o "$dir/answer" "$DEVOPS_API/v3/plugins/job/repository" || { cat "$dir/answer"; exit 1; }
field() { jq -r ".data$1 // empty" "$dir/answer"; }

url=$(field .url)
export GIT_USERNAME="$(field .username)" GIT_PASSWORD="$(field .token)" GIT_TERMINAL_PROMPT=0
export GIT_CONFIG_COUNT=1
export GIT_CONFIG_KEY_0="credential.$(printf %s "$url" | sed -E 's#^(https?://[^/]+).*#\1#').helper"
export GIT_CONFIG_VALUE_0='!f() { test "$1" = get && printf "username=%s\npassword=%s\n" "$GIT_USERNAME" "$GIT_PASSWORD"; }; f'
field .ca_certificate > "$dir/ca.pem"
if [ -s "$dir/ca.pem" ]; then export GIT_SSL_CAINFO="$dir/ca.pem"; fi  # never turn the verification off
export GIT_AUTHOR_NAME="$(field .commit.author_name)" GIT_AUTHOR_EMAIL="$(field .commit.author_email)"
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
trailers=$(field '.commit.trailers | join("\n")')
rm "$dir/answer" "$dir/header"

cd "$dir"
git clone --depth 1 "$url" work
cd work
# … make the changes …
git add -A
git commit -m "docs: update the manual" -m "$trailers"
git push || { echo "The push was refused, see above. Is the branch protected?"; exit 1; }
```

The platform revokes the token when the run is over, for whatever reason. GitLab makes a bot user, a member of the
project, for each such token, and removes it some time later. The platform does not take it for a member, and no plugin
gets events of it.

#### How a run ends

A run is `queued`, `running`, `success`, `failed` or `cancelled`. `reason` says why it was no success, `message` more:

| `reason` | |
|---|---|
| `exit_code` | It ended with the `exit_code`; 127 when its program is not in the image. A job of a plugin with `free_ai` ends with 75 only when the usage limit of the free AI model stopped it: the page then says so and advises a setting with a key |
| `timeout` | It ran for longer than `timeout`, from the start of the container on. Or it ended with 124, as the command `timeout` does: a job that has to save something stops itself a few minutes earlier, as the platform gives it no time for that |
| `out_of_memory`, `disk` | It used more than it may |
| `image` | The image cannot be pulled |
| `not_started` | It did not start within 30 minutes, e.g. as the image was still being pulled or the cluster had no room |
| `agent` | The container is gone, its node went down, or the site refused to start it |
| `cancelled` | By a person |
| `overlap` | Never started: at the scheduled time the job was still queued or running here |
| `requirement_missing` | Never started: the project lacks what the plugin `requires` |
| `plugin_disabled`, `project_switched_off` | Disabled (also when enabled again) or removed; switched off in the project |

- 5 runs go at a time on the whole site (its administrators can change that), the others wait and start in their order.
- **A run has one container.** One that is gone is a failure.
- A run keeps the image, limits, scopes and settings it was started with. An update of the plugin leaves it alone, also
  while it waits.
- The members of the project see the runs, with their inputs, links and files, and the end of the log, also while it
  runs: the last 10,000 lines, 1,000,000 characters at most. The plugin's secrets and the token are replaced by `***`.
- The logs and files are deleted after 30 days. When the files of all plugins together take more than 5 GB, the oldest
  runs lose theirs earlier, but keep their logs. The site's administrators can change both. The runs stay, also after
  the plugin is removed; with the project they go.

### CI/CD variables

```yaml
ci_variables:
  - { key: SONAR_URL }
  - { key: SONAR_TOKEN, masked: true }  # also protected: true; both are false without it
```

What a plugin sets in the GitLab projects for the pipelines there, such as the address and token of another system. The
plugin calls, with a [token of its own](#calling-the-api) or of a job's run, not with a user's:

| Request, below `/v3/plugins/projects/{project_id}` | |
|---|---|
| `GET /ci-variables` | The names that the plugin has set, also those that the project has of its own (`ci_variable_taken`), and that were not deleted since |
| `PUT /ci-variables/{key}` | `{"value": "…"}`, 10,000 characters at most: creates the variable or changes its value. 204 |
| `DELETE /ci-variables/{key}` | 204, also when there is none of the plugin's. If GitLab does not answer, the platform deletes it later |

| Error, in `code` | |
|---|---|
| 403 `ci_variable_not_declared` | The installed version does not declare the `key`. A new version can set its new ones once it is the installed one |
| 409 `project_not_ready` | The project is still being created: try again later |
| 409 `ci_variable_taken` | The project has a variable of that name, for any environment, that the plugin did not set, or another plugin had the name first. Nothing is changed |
| 422 `ci_variable_refused` | GitLab does not take the value. A `masked` one needs 8 characters or more, without spaces and line breaks |
| 502 `ci_variable_failed` | GitLab refused for another reason, or does not answer. It may have set it all the same: try again |

- No scope is needed: an administrator approves the names with the package, a new one with its update. The project must
  have switched the plugin on, or the plugin needs `projects: all`.
- Names that begin with `CI_`, `GITLAB_`, `DEVOPS_`, `III_` or `IIIDEVOPS_`, in any case, are refused at the upload:
  GitLab and the platform set those. A package can have 20.
- The variable is for all environments, and `$` in it is not expanded. `masked` and `protected` are applied when the
  plugin sets it, so after an update that changes them, set it again.
- Nobody can read a value here, but the members of the project who may see its CI/CD settings, and its pipelines, can.
- **They are deleted** within about a minute when the plugin is removed, or switched off in the project, and when an
  update does not declare them any more. After switching it on again, or installing it again, the plugin has to set them
  anew. One that remembers what it set in its [database](#database) must compare that with `GET /ci-variables`: a backup
  that was restored still says that they are set. Disabling the plugin keeps them. While GitLab does not answer, the
  platform goes on trying every minute. The name stays the plugin's for up to 10 minutes after that: until then another
  plugin gets 409 for it.
- Setting and deleting are in the platform's audit log, without the value.
- The variable's description in GitLab is `Set by the DevOps plugin <name>`. Only a variable with that description is
  changed or deleted, so one that a user made anew, or whose description they changed, is theirs.

### Reports

`view` tells the ui how to draw a report as a table. Paths are keys and list positions joined by dots.

| Field | Meaning |
|---|---|
| `rows` | Path of the list; each item is a row |
| `severity` | Path, in an item, of its severity; the summary counts by it. Leave out when there is none, e.g. an SBOM |
| `columns` | `title`, `path` in an item, and `type`: `text` (default), `severity`, `link` or `source`. Since platform 0.6 the `title` can also be one per language, `{ en: Package, zh-TW: 套件 }`, `en` required. Since then also `verdict`, see [Good or bad](#good-or-bad) |
| `figures` | Optional: up to 8 numbers about the whole report, see below |
| `document` | Optional: how to draw the report as a document to print and hand over, see below |
| `url` | Optional, since platform 0.6: path, from the top of the file, of the address of the whole report in the tool; http or https. The ui shows a button to it. Best is a page that stays, as the button cannot say of which run it is |
| `verdict` | Optional, since platform 0.6: whether the whole report is good, see [Good or bad](#good-or-bad) |
| `fixed_in` | Optional, since platform 0.6: path, in an item, of the version, or list of versions, that fixes it. The ui uses it to say what to upgrade to |

**Platform 0.5.x refuses a package with one of the fields that came with 0.6, or the `title` of a column by language.**
Such a package should say `min_platform_version: "0.6"`; one that must install on 0.5.x too has to leave them all out.
Reports from before an update of the package do not get them.

`source` is a file path in the repository and can have a `line` path.

The lists of reports, the overview, a pipeline's summary and the trend show how many items a report has, and how many of
each severity. A tool that measures instead of finding things names its own numbers, in place of the number of items or
next to the severities:

```yaml
figures:
  - { key: bugs, title: Bugs, path: measures.bugs }  # path from the top of the file
  - { key: coverage, title: { en: Coverage, zh-TW: 覆蓋率 }, path: measures.coverage, type: percentage }
```

`type` is `number` (default) or `percentage`. A path without a number shows as "—" and not as 0: leave out the coverage
of a project without tests. Keep a `key` in later versions, as the trend goes by it. It cannot be `items` or a severity.

#### Good or bad

Since platform 0.6. `verdict` says which values are good, by words or by a range of numbers. The platform decides on the
colors, icons and texts, the same for every plugin.

```yaml
verdict:                     # of the whole report
  path: quality_gate         # from the top of the file
  pass: [Passed]
  fail: [Failed]
columns:                     # of a column's values: the same without path
  - { title: Coverage, path: coverage, verdict: { pass: { min: 85 } } }
```

| Rule | Good | Bad | Shown as it is, in gray |
|---|---|---|---|
| Words: `pass`, `fail` or both | Exactly a word of `pass` | Exactly a word of `fail` | Any other |
| Range: `pass` with `min`, `max` or both | A number from `min` to `max`, the limits too | Any other number | |

- No value shows as "—" and is not bad; neither is a value that is no number where the rule is a range.
- Numbers are compared as the file has them, not rounded.
- Words are texts of up to 200 characters, up to 50 in a list. `true` in the file is the word `"true"`, in quotes in
  `plugin.yaml`.
- Refused: a range together with `fail`, a word in both lists, `min` above `max`, a `min` or `max` that is no number
  (`true`, `"85"`), and two columns with the same `path` and different rules.

#### The document

```yaml
document:
  title: { en: SAST report, zh-TW: 白箱檢測報告 }  # every title here: a text, or one per language of the ui
  info:                    # about the whole report; paths from the top of the file
    - { title: Scanner, path: scan.scanner.version }
    - { title: Tested at, path: scan.start_time, type: time }
  name: name               # heading of an item
  description: description # Markdown
  details:                 # type: text (default), link or source, which can have line and end_line
    - { title: File, path: location.file, type: source, line: location.start_line, end_line: location.end_line }
  categories: { rows: identifiers, type: type, name: name, url: url }  # a list in each item; paths from its entries
  top: { title: Files with the most vulnerabilities, path: location.file, limit: 5 }
  counts:                  # items per category of a type
    - { title: OWASP Top 10, type: owasp }
```

Only `title` and `name` are required. The path of a detail may go through a list without a position:
`artifact.locations.path` has the paths of all locations.

#### How a report is read

When a pipeline changes, the platform looks for the job of each report and stores one report per pipeline. A pipeline
without the job, i.e. with the plugin switched off, gets none. When a job is retried, its newest run counts. A
`parallel` job is not found, as GitLab numbers its names.

| Status | When | `reason` |
|---|---|---|
| `running` | The job has not finished, or the plugin's service is still asked for the report | |
| `success` | The report was read | |
| `failed` | The job did not succeed, or the report cannot be read | `job_failed`, `job_canceled`, `job_skipped`, `artifact_forbidden`, `artifact_unavailable` (GitLab error, tried again), `artifact_too_large`, `invalid_json`, `unexpected_format` (no list at `rows`), `service_unavailable` ([from the service](#a-report-from-the-service)) |
| `not_found` | The job succeeded without the file, or its artifacts expired before they were read | `artifact_missing` |

So a scanner should exit 0 when it finds something: the report of a failed job is not read.

- The file can be 20 MB; the download stops there.
- Only the values at the paths of the view are kept, as text, numbers or booleans: a list is joined by commas, an object
  is dropped, text is cut at 2000 characters (a document's description at 10,000), and a `link` that is not http(s) is
  dropped.
- At most 2000 rows or 4 MB are kept, the most severe first; the summary and the figures of the document count all of
  them.
- Severities are `critical`, `high`, `medium`, `low`, `negligible`, `info` and `unknown`, in any case; any other word is
  `unknown`.

A report keeps the view it was made with, and a pipeline that began before the package was updated is read as the old
version declared. Old reports therefore look the same after the package was updated or removed. The exception is a
package that gets a `document`: the reports from before get it too, read again from the artifact. One whose artifact is
gone keeps its rows, and its document says that it is not complete.

#### A report from the service

When no job can write the report to a file, as with SonarQube, whose token in the CI cannot read results, the plugin's
service gives it:

```yaml
reports:
  - id: sonarqube
    job: sonarqube::finalize
    from_service: /reports/scan  # instead of artifact
```

Once the job succeeded, the platform sends a `POST` to this path, with the
header `X-DevOps-Plugin-Key` as with [events](#receiving-events) and this body:

```json
{"report": "sonarqube", "project_id": "…", "branch": "main", "commit": "…", "pipeline_id": 31, "job_id": 5}
```

| Answer, within 30 s | |
|---|---|
| 200 with the JSON | Read as a file is, with the same limits |
| 202, any other status, or none | Asked again after 15 s, then less and less often, for about 6 hours. Then the report is `failed` with `service_unavailable`, and `message` has the last reason |

- The report is `running` meanwhile. The same report can be asked for more than once.
- While the plugin is disabled, starts or is updated, nothing is asked and no try is counted: reports of jobs that end
  then are asked for afterwards. After 7 days they are `failed`.
- `routes` must not include the path. When the job runs again, the report is asked for anew.
- A package that gets a `document` later does not give it to the reports from before with all their values: their
  document says that it is not complete.
- A job that knows that there will be no report says so with an artifact by the name `no-report`, since platform 0.6: the
  service is not asked, and nothing is shown, so what was the latest report still is. The file can be empty, and must not
  expire:

  ```yaml
  artifacts:
    name: no-report
    paths: [ no-report ]  # made only when there is no report
    expire_in: never
  ```

#### A scan of a tag that changes a current state

A tool such as SonarQube has one current state for each project. A scan of an older commit, such as for a tag that is made
later, would put it back. So on a tag, the job asks first, with the project's `DEVOPS_TOKEN` as a bearer token. Since
platform 0.6:

`GET $DEVOPS_API/v3/plugins/<plugin>/scan?commit_id=<the full SHA>&pipeline_id=<of the tag>` answers
`{"data": {"scan": true, "reason": "…"}}`. It is `false` when the plugin has a report of the commit, or an earlier
pipeline of the last day is making it; when the commit does not contain the last one scanned; and when the platform
cannot tell. Take no answer for a no as well, and let nothing scan unless it was told to: with `allow_failure`, the jobs
after one that failed run. A scan job of an old tag that is run again on its own does not ask, so start with the job that
asks. The platform goes by the reports that it has.

#### The state of each report

A plugin with the scope `report:read` can ask for the figures of all testing tools, see [Calling the
api](#calling-the-api). `GET /v3/plugins/report/summary?project_id=` takes a `pipeline_id`, for the reports of that
pipeline alone, or a `commit_id`, for the newest successful run of each report on it: what a tag's pipeline did not scan
then comes from the branch's. The figures are in `test_summary`. Before platform 0.6 a `commit_id` gives those of its
newest pipeline with a report.

It also has `reports`, the state of each report that the pipeline has or is going to have: `plugin`,
`report_id`, `title`, `status`, `reason`, `pipeline_id` and `job_id`. It is empty for a pipeline without scans. `running`
is also a job that has finished but was not read yet, and one that somebody ran again: `test_summary` can still have the figures
of the run before. So take the figures as final once none is `running`, and compare the `job_id`s to see that a job ran
again. Two hours after the pipeline ended, a report that was never read is `not_found` without a `reason`, unless the
plugin's service is still asked for it. A scan behind a manual job that nobody starts stays `running`: do not wait for
it without a limit of your own. The field is there since platform 0.6.

A scan can be several jobs. For a report that is not there, `failed_job_ids` has those of them that failed, found through
`needs` and `dependencies` in the plugin's CI file, starting from the report's job. Each comes after the ones it waits
for, so the log of the first tells why. It is empty when none failed or the platform does not know.

Asked for a `commit_id`, each state is that of the newest pipeline with the report, and `pipeline_id` says which. While
a tag's scan runs, it is `running`, and the figures are still those of the branch; when it failed, they stay so. So for
a release, wait until none is `running`, and take a report as that of the state only if the `job_id`s are the same.

## CI files

Every project that includes `plugin-ci` loads the CI files of every enabled plugin, switched on there or not. So:

- Only jobs at the top level: no `variables`, `default`, `workflow`, `include` or other global keywords.
- Job names, also hidden ones, start with the plugin's name: `semgrep::sast`, `.semgrep-rules`.
- Every job has `rules`, of its own or through `extends` or `!reference`. Each rule is `when: never`, or its `if` is
  `$CI_COMMIT_BRANCH =~ $III_<ID>` (the `id` in capitals) or, for tags, `$CI_COMMIT_TAG && $III_<ID> =~ /\^/`, alone or
  followed by `&& ...`. `||` is refused; write a second rule instead.
- A scan that also runs when a tag is pushed, such as for a release, has these rules, in this order. The first is met
  where the scan is on for any branch. Without the second, GitLab takes the third as met on tags and merge requests
  where the scan was switched off for every branch, so also a job that is not for tags needs it. A platform before 0.6
  refuses a package with the first rule.

  ```yaml
  rules:
    - if: $CI_COMMIT_TAG && $III_EXAMPLE =~ /\^/
    - if: $CI_COMMIT_BRANCH == null
      when: never
    - if: $CI_COMMIT_BRANCH =~ $III_EXAMPLE
  ```

- Give every job of a scan `allow_failure: true`, so that a tool that goes wrong does not hold up the build, the deployment
  or a release. GitLab then runs the jobs after a failed one too, whatever the kind of failure. A job that needs what
  another prepared has to check it first and fail otherwise:

  ```yaml
  example::prepare:
    allow_failure: true
    after_script:
      - if [ "$CI_JOB_STATUS" = success ]; then echo EXAMPLE_PREPARED=true > prepare.env; fi
    artifacts:
      reports:
        dotenv: prepare.env
  example::scan:
    allow_failure: true
    needs: [ example::prepare ]
    script:
      - if [ "$EXAMPLE_PREPARED" != true ]; then echo "example::prepare failed"; exit 1; fi
  ```

- `extends` and `!reference` in `rules` only point to jobs in the same file.
- `III_*`, `CI_COMMIT_BRANCH` and `CI_COMMIT_TAG` are never set in the file.
- A variable that projects may set does not belong in the job's `variables`: GitLab prefers those to the project's
  global ones, so its value would be ignored without a word. Give it a default in `script` instead, such as
  `export X="${X-default}"`, or, for `image`, through a rule with `variables`. The upload does not check this.
- `needs` and `dependencies` only name jobs in the same file; `needs` with `optional: true` can name any job.
- Keys are plain strings: no `<<` merges and no leading colon, because GitLab reads those differently. Use `extends`
  or `!reference` instead; anchors and aliases of whole values are fine.
- Job names, also hidden ones, are not used in two files of the package.

A `stage` must exist in the project, or GitLab refuses the whole pipeline, even where the job is switched off. The
project templates include the platform's shared stages, with `scan` among them; a project that defines its own `stages`
must keep them. Only `.pre` and `.post` always exist.

The jobs of a plugin that is disabled or removed stay in every project as stubs: same name, `when: never`. A project can
have a job of the same name in its own `.gitlab-ci.yml`, for example with only `variables`, or extend one, and its whole
pipeline would be invalid without the plugin's job. The limits:

- A project that gives such a job `rules` of its own runs the stub, which only prints a line.
- A project whose job `needs` a plugin's job has to write `optional: true`, because the plugin can be off.
- An update that no longer has a job of the version before leaves no stub of it.

`III_<ID>` is a CI/CD variable of the project, which the platform sets when somebody switches the job on or off for a
branch. Switching a job on for a branch that the project does not have answers 404 (`branch_not_found`).

## Calling the api

What a plugin's service calls the api with, and what it can call.

A token starts with `devops_plugin_` and lasts 5 minutes. There are two kinds, and a third for
[jobs](#the-token-of-a-run):

| Token | May do |
|---|---|
| For a user | What the user may do **and** the plugin's approved scopes allow |
| For the plugin alone | What the scopes allow, on endpoints that take a request without a user |

The service buys the token for the plugin alone with `DEVOPS_PLUGIN_CREDENTIAL`, and a new one before the 5 minutes are
over. The token for a user comes with each request of theirs, in `Authorization` ([Routes](#routes)).

```
POST /v3/plugins/token                          below DEVOPS_API
Authorization: Bearer <DEVOPS_PLUGIN_CREDENTIAL>

{"data": {"token": "devops_plugin_…", "expires_in": 300}, …}
```

Every answer with content has it in `data`. Of a list with pages, `data` has `items` and `pagination`. An error is a
JSON object with `detail`, a text for people, and in `parameters` the word that this page names, such as
`project_ai_missing`, as `reason`. Some have it as `code` too. A platform before 0.6 has some of them only as `code`.

- Both only reach the projects that switched the plugin on, also for a system administrator. The project's owner or a
  system administrator does that. `projects: all`, which an
  administrator approves with the package, lifts it. The switches stay when the plugin is disabled or updated, and go
  when it is removed.
- Each request reads the plugin, the user and the switches anew: disabling or removing the plugin, switching it off in a
  project, disabling the user and signing out everywhere take effect at once. Enabling the plugin again does not bring
  its old tokens or credential back. An update never widens a token already
  issued.
- An endpoint that is not in the table below is closed to plugins.
- The credential only buys tokens for the plugin alone, never for a user. Disabling the plugin ends it for good, so
  disabling and enabling is how to replace one that leaked. It can change; the container is then started anew.
- The platform's audit log and a project's activities name the plugin next to the user.

| Scope | Endpoint, below `/v3` | For the plugin alone |
|---|---|---|
| `user:read` | `GET /me`: who the user is: `id`, `username`, `first_name`, `last_name`, `full_name`, `email`, `phone`, `department`, `title`, `groups`, `role`, `is_superuser` (a system administrator), `last_login` | |
| `project:read` | `GET /projects`, by `identifier` (repeatable) or `search`; `GET /projects/{project_id}` | |
| | `GET /plugins/projects`, `GET /plugins/projects/{project_id}`: `id`, `identifier`, `name`, `description`, `owner_id`, `repo_id`, `parent_id`, `is_disabled`, `create_at`. The list is without the projects still being created; asked for one of them, this and the next endpoint answer 409 `project_not_ready` | only |
| | `GET /plugins/projects/{project_id}/members`: `user_id`, `username`, `full_name`, `role` (`admin` or `member`) of the members, the owner among them: an `admin`, unless they are a member with another role. No email | only |
| `user:read` and `projects: all` | `GET /plugins/users`, `GET /plugins/users/{user_id}`: `id`, `username`, `first_name`, `last_name`, `full_name`, `email`, `department`, `title`, `groups` (`id`, `name`), `is_active` (false: disabled), `is_admin` (a system administrator), `keycloak_id`. Without the users who are not provisioned or were deleted. 403 `plugin_needs_all_projects` without `projects: all` | only |
| `release:read` | `GET /projects/{project_id}/releases`. `pipeline_id` is the last successful pipeline when the release was made, not the tag's | |
| | `GET /projects/{project_id}/releases/pipeline?tag=`: `id`, `status` and `commit_id` of the newest pipeline of the tag itself. `id` and `status` are null when none ran, as in a project without CI. 404 with the `reason` `git_tag_not_found` without the tag. Since platform 0.6 | only |
| `report:read` | `GET /plugins/summary/latest?project_id=` and `GET /plugins/report/summary?project_id=&pipeline_id=`: the summaries of all testing tools, the last with [the state of each report](#the-state-of-each-report) | yes |
| `source:read` | `GET /projects/{project_id}/source?tag=`: the source code of a tag as a zip. With `&commit_id=` (8 to 40 characters) that of this commit, also after the tag was moved or deleted; platform 0.5 ignores it. The download is in the project's activities. GitLab limits how many archives it makes a minute | yes |
| `activity:write` | `POST /projects/{project_id}/activities` with `action`, `message`, `target_type`, `target_id` and `extra_data` (4 KB). The action is stored as `<plugin>.<action>` | yes |
| `project_ai:read` | `GET /projects/{project_id}/ai`: provider, model and **token** of the project's default AI setting, or of `?token_id=`. 404 `project_ai_missing` when there is none that is on, or it has no token (the free OpenCode) and the plugin lacks `requires.free_ai`; with it, `token` is null. Each read is in the audit log. Providers can be added: answer one you do not know with an error of your own | yes |
| | `POST /projects/{project_id}/ai/usage`: [what a call to the AI provider used](#ai-usage). 204 | only |
| | `GET /ai/token-management/project/{project_id}/tokens`: the project's AI settings without their tokens, to let a user choose | |
| none | `GET /plugins/projects/{project_id}/ci-variables`, `PUT` and `DELETE …/ci-variables/{key}`: the [CI/CD variables](#cicd-variables) of the manifest | only |
| `repo:read`, `repo:write` | `POST /plugins/job/repository`: a GitLab token for [the project's repository](#the-projects-repository), to clone or to push. Only for a running [job](#jobs), not for a service | |

"Only" endpoints refuse the token for a user, with 403 `plugin_not_allowed`. Their lists have pages (`page`, `limit` up
to 100) in a fixed order, and come whole with `?all=true`, where `data` is the list itself.

To make accounts in another system, a plugin needs the users' email, and so both `user:read` and `projects: all`. With
`project:read` alone it can show who the members of a project are, no more.

The AI token is the project's own and lasts: keep it in memory only, never in a log, an answer or a page. The platform
masks the keys the project has in the log of a job, but not one that was replaced during the run, nor any in the log of
a service.

#### AI usage

A plugin calls the AI provider itself, so only it knows what a call used. Report each call to
`POST /projects/{project_id}/ai/usage`, also one that failed; the project's members see it as an estimate of the plugin.

```json
{"key": "3f0c…", "provider": "openai", "model": "gpt-5", "feature": "summary", "input_tokens": 1200,
 "output_tokens": 300, "cached_tokens": 800, "cache_write_tokens": 100, "succeeded": true, "duration_ms": 5400}
```

- `key` (up to 100 characters), `provider` and `model` are required. The key is yours for this one call, such as a
  random UUID: a report sent again with the same key counts once, and is answered with 204 as well. Two calls with one
  key lose the second.
- `input_tokens` is all of the input. `cached_tokens` are those of it read from the provider's cache, and
  `cache_write_tokens` those written to it; they cost less and more than the rest. Anthropic leaves both out of its
  `input_tokens`, so add `cache_read_input_tokens` and `cache_creation_input_tokens` to it. OpenAI has them in
  `prompt_tokens_details`, already counted in `prompt_tokens`.
- Leave out a number you do not know: it is shown as unknown, not as 0. A platform that does not know
  `cache_write_tokens` yet ignores it.
- `feature` says what the call was for; without it, it is the job's id, and for a service only the plugin is shown.
- The platform estimates what the call cost when the report comes, from the public prices at
  [models.dev](https://models.dev). It finds the price by `provider` (`anthropic`, `openai` or `opencode`) and `model`,
  as the provider writes them; without one the amount is shown as unknown. Report `cached_tokens` whenever the provider
  gives it: without it all of the input counts at the full price, and the amount is mostly too high.
- Never send what was asked or answered.
- Who asked is taken from the token: the user of a token for a user, whoever started the job, or nobody. A job has to
  report before its program ends, as its token ends with it.

Whether a user may see a project: `GET /projects/{project_id}` with the user's token answers 403 if not.

## Events

The platform tells a plugin what happens to users, projects and members. Its service gets a request, as described
here; `events` in a job [start that job](#events-that-start-a-job) instead.

```yaml
events: [project.created, project.deleted, member.added, member.removed]
```

- On the top level this needs a `service`. The `user.*` types need the scope `user:read` and `projects: all`.
- No route may let a request through to `/events`, not even `/**` or `/{x}`: it would come with the platform's key, so a
  user could make up events.
- Events of a project come only if it switched the plugin on, or with `projects: all`.

| Type | Data |
|---|---|
| `user.created`, `user.updated`, `user.enabled`, `user.disabled` | `user_id` |
| `user.deleted` | `user_id`, `username`, `keycloak_id` |
| `project.created`, `project.updated` | `project_id` |
| `project.deleted` | `project_id`, `identifier`, `repo_id` |
| `member.added`, `member.removed` | `project_id`, `user_id` |
| `report.completed` | `project_id`, `report_id` |

### Receiving events

```
POST /events
X-DevOps-Plugin-Key: <DEVOPS_PLUGIN_REQUEST_KEY>
Content-Type: application/json

{"id": "8c1c…", "type": "member.added", "at": "2026-12-23T06:46:50.132290+00:00", "project_id": "…", "user_id": "…"}
```

The data are ids; the plugin asks the api for the rest ([Calling the api](#calling-the-api)). `at` is when it happened.

| Event | Then |
|---|---|
| `user.created`, `user.updated`, `user.enabled`, `user.disabled` | `GET /v3/plugins/users/{user_id}`. After `user.updated` nothing may look different: it also comes for a new phone number, which plugins do not get |
| `project.created`, `project.updated` | `GET /v3/plugins/projects/{project_id}`. After `project.updated` also its members when `owner_id` changed: the owner is always a member, and a change of owner sends no `member.added` or `member.removed`. It also comes for what is not in the answer, such as the dates |
| `member.added`, `member.removed` | `GET /v3/plugins/projects/{project_id}/members?all=true`, and make the other system's list the same. `GET /v3/plugins/users/{user_id}` for a user the plugin does not know yet |
| `user.deleted`, `project.deleted` | Nothing to ask, the event has what is needed to find them elsewhere |

404 says that the project is gone, and the user gone or not there yet: the event is handled, nothing to do. 403 for a
project says that it switched the plugin off since. Answer 2xx to both, or the event is sent again. 409
`project_not_ready` says that the project is there, but still being created: keep what you have of it.

To compare everything, when the service starts and from time to time:

1. `GET /v3/plugins/users?all=true` (with `user:read` and `projects: all`), then `GET /v3/plugins/projects?all=true`,
   and for each project `GET /v3/plugins/projects/{project_id}/members?all=true`. A token lasts 5 minutes; get a new one
   on the way.
2. Add and change what differs. Ask for a list with `?all=true` rather than by pages: when a user is deleted between two
   pages, another one moves to the page already read and would seem to be gone.
3. What the plugin has and the lists have not was deleted, the project switched the plugin off, or it is not ready.
   Before you delete anything of a project, ask for that one: only 404 says that it is gone. Any other error but 403
   says nothing: skip that project and go on with the others. Remove only what came from the platform, and nothing when
   a request failed.

Rules for the service:

- **Check `X-DevOps-Plugin-Key`** as for every other request ([Routes](#routes)), and refuse what comes without it.
- **Answer 2xx** within 30 seconds, once the event is stored or handled. Any other answer, also a redirect, is a
  failure. The body of the answer is not read.
- **The same event can come twice**, for example when the platform did not get the answer. It then has the same `id`:
  handling it again must do no harm.
- **Order.** Events of one project come one after the other, and so do those of users; an event that fails holds back
  the later ones of its project. Only for events of the same transaction is this certain to be the order in which things
  happened. So `report.completed` can come before `project.created`. Between projects, and between users and projects,
  there is no order: a `member.added` can come before the `user.created` of its user.
- **An old event can come after newer ones**, when an administrator sends one again that was given up: a `member.added`
  of someone who has left since. Ask the api how it is now, rather than do what the event says.
- **Compare everything from time to time**, at least each time the service starts. While the plugin is disabled nothing
  is kept for it, what waited is dropped, and a project's events are dropped while it has the plugin switched off. An
  event that keeps failing is given up, and none is kept longer than 30 days.

A failed event is tried again after 10 seconds, 30 seconds, 1, 5 and 15 minutes, 1, 3, 6 and 12 hours. Then it is given
up, and the later ones of its project go on. While the plugin's container does not serve, because it starts, is ill or
its database is copied, events wait without that counting.
