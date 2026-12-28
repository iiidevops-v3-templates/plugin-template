# Plugin template

[繁體中文](README.zh-TW.md)

A plugin for III DevOps that installs as it is, to start your own from. It adds a scan to a project's pipeline that finds
`TODO` and `FIXME` in the code, and the platform shows the result as a report. There is nothing to fill in first.

**Is this your first plugin? Follow the [tutorial](docs/tutorial.md).** It goes step by step from a new project to the
report, without installing anything on your computer.

If you know the way already:

1. Change `plugin.yaml` and `ci/scan.yml`, and push.
2. Wait for the pipeline, open its job `plugin::package` in GitLab and select **Download**. That zip file is the plugin.
3. Ask a system administrator to upload it at **System Settings > Plugins**.

## Files

| File | What it is for |
|---|---|
| `plugin.yaml` | The plugin's name and version, and what is in it |
| `ci/scan.yml` | The CI job that scans |
| `docs/tutorial.md` | The tutorial, and a table of what kind of plugin to make for what |
| `docs/specification.md` | All that a plugin can have, and what its programs get from the platform |
| `docs/plugin.schema.json` | Tells an editor the fields of `plugin.yaml`, as of platform version 0.6.0-beta.1 |
| `.jobs/package.gitlab-ci.yml` | Checks `plugin.yaml` and makes the zip file |
| `.gitlab-ci.yml`, `iiidevops/` | Belong to the platform; leave them in place |

Only `plugin.yaml` and `ci/` go into the zip file.

## What it needs

- III DevOps 0.5.0 or newer.
- CI jobs that can pull the image `python:3.14-slim` and install the checker from PyPI. For a site without internet
  access, see [A site without internet access](docs/tutorial.md#a-site-without-internet-access) in the tutorial.

## License

The template is under the [MIT License](LICENSE); how to license the plugin you make is up to you.
