# Notebook: a plugin with a service, a page and jobs

[繁體中文](README.zh-TW.md)

An example of a plugin for III DevOps that uses each part of a plugin once: a service with a database, a page in the project,
events and jobs. Copy the parts that you need. It is not for real work.

This is the branch `notebook-example` of the [plugin template](https://github.com/iiidevops-v3-templates/plugin-template). If you have not made
a plugin yet, start with the [tutorial](https://github.com/iiidevops-v3-templates/plugin-template/blob/master/docs/tutorial.md) on the
branch `master`. A plugin that only scans in CI needs nothing from here.

It needs III DevOps 0.5.0 or newer, and a site that runs the container service for plugins.

## What it does

In each project it has a page where members add notes and files, and see the members and events that the platform told the
plugin about. It also has two jobs:

| Job | Started | |
|---|---|---|
| `write_note` | By the project's owner or a system administrator | Shows every type of input. Writes `NOTEBOOK.md` to a branch of the project, with a sentence by the project's AI model if asked to |
| `summary` | By any member, daily at 02:00 UTC, and by events | Keeps a file `summary.txt` with who the members are and what started it |

## Files

| To learn how to | Read |
|---|---|
| Say what a plugin consists of and what it may do | `package/plugin.yaml` |
| Make a page that follows the platform's language and theme, and calls the service | `package/ui/` |
| Use one image for the service and the jobs | `image/Dockerfile`, `image/notebook/__main__.py` |
| Call the platform, and get a token for it | `image/notebook/devops.py` |
| Answer requests, and check that they come from the platform | `image/notebook/service.py` |
| Make tables, and change them in a later version | `image/notebook/database.py` |
| Take events, and make up for those that were missed | `image/notebook/mirror.py` |
| Write a job, keep files, and use the project's AI setting | `image/notebook/job.py` |
| Clone the project's repository, commit and push | `image/notebook/repository.py` |
| Build the image and put its digest into the package | `build.py` |

`plugin.schema.json` tells an editor the fields of `plugin.yaml`, as of platform version 0.5.2.

## Build it and install it

You need Docker, Python 3.11 or newer, and a registry for the image. The platform pulls the image without signing in: use
one that everybody can read, or ask the administrator of the host to set up the login first.

```bash
git clone --branch notebook-example --single-branch https://github.com/iiidevops-v3-templates/plugin-template.git notebook
cd notebook
docker login registry.example.com
./build.py registry.example.com/acme/notebook
```

Replace the address of the registry with yours. The script builds and pushes the image, and writes `dist/notebook-1.0.0.zip` with the digest
of that image in it. Then, as a system administrator:

1. Upload the zip file at **System Settings > Plugins**, look through it and approve it.
2. Open its settings and fill in `password`. Any text will do: nothing uses it.
3. Turn on the plugin's switch. Its service starts within a minute.
4. In **Project List**, select **Edit** for a project, open **Plugins**, and let the plugin in.

The project now has **Plugins > Notebook (example)** in its menu, and the two jobs.

For an update, change `version` in `package/plugin.yaml`, run `build.py` again and upload the new zip file.

## Make it your own

Install it once as it is, so that you know that the site and the registry work. Then:

- Change `name` and `title` in `package/plugin.yaml`. The name is also in the branch `notebook/note`, in
  `image/notebook/job.py` and `package/plugin.yaml`, and in the name of the zip file, in `build.py`.
- Leave the lines `image: registry.example.com/notebook@sha256:000…` as they are. `build.py` puts your image there.
- Take out the parts that you do not need, from `package/plugin.yaml` first and then the code for them. If you take out the
  page, also take out the lines about `package/ui` in `build.py`.
- Ask for less: take out the `scopes`, `events` and `egress` that you do not need, and `projects: all` too if you can. The
  administrator who approves the plugin sees all of them.
- Never write tokens and passwords to the log.
- Events and jobs can come twice. `receive` in `mirror.py` shows how to handle an event only once.

## License

The example is under the [MIT License](LICENSE); how to license the plugin you make is up to you.
