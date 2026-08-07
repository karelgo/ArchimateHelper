# Installing on Dataiku DSS

This procedure was run end to end against a real DSS instance
(`ARCHIMATE_HELPER` on a Dataiku Cloud trial). Everything below is what actually
worked, not what should work.

## What you need

- A DSS project you can write to.
- Permission to create a **managed folder**. On some instances this is a
  connection-level permission held by administrators — see
  [step 2](#2-create-the-managed-folder) if DSS refuses.
- Nothing else. No code environment changes: the backend imports only Flask,
  which every DSS Python environment already has.

## 1. Put the `app/` package in the project library

DSS puts `lib/python/` on the Python path of every code process in the project,
so the package only has to land there.

**Through the UI:** *… > Libraries* (the `</>` menu, "Edit library"), then create
the folder `python/app` and upload the tree. Keep the directory structure
exactly as in this repository — `app/model/`, `app/interview/`,
`app/viewpoints/`, `app/export/`, `app/storage/`, `app/llm/`, and
`app/interview/questions.json`.

**Through the API** (what was used here), one POST per file:

```bash
curl -u "$DSS_API_KEY:" -X POST --data-binary @app/config.py \
  "$DSS_URL/public/api/projects/$PROJECT/libraries/contents/python/app/config.py"
```

Note it is `POST`, not `PUT`. `PUT` returns `405 Method Not Allowed` on this
endpoint.

To upload the whole package:

```bash
find ./app -type f \( -name '*.py' -o -name '*.json' \) | while read -r f; do
  rel="${f#./}"
  curl -sS -u "$DSS_API_KEY:" -X POST --data-binary "@$rel" \
    -o /dev/null -w "%{http_code} $rel\n" \
    "$DSS_URL/public/api/projects/$PROJECT/libraries/contents/python/$rel"
done
```

Verify with `GET .../libraries/contents/` — you should see the full tree under
`python/app/`.

You do **not** need to touch `external-libraries.json`: `lib/python` is on the
path by default. Only edit its `pythonPath` if you put the package somewhere
else.

Reference: [Reusing Python code](https://doc.dataiku.com/dss/latest/python/reusing-code.html)
and [Project libraries](https://developer.dataiku.com/latest/concepts-and-examples/project-libraries.html).

## 2. Create the managed folder

In the project flow: **+Dataset > Folder**, name it exactly
`archimate_sessions`, save. This is where session JSON documents live.

If DSS answers *"You may not create a managed folder on connection …"*, your
profile lacks the connection-level right to create managed folders. This is a
connection permission, not a project permission, so being the project owner is
not enough. Two ways out:

1. **The proper fix.** Ask an instance administrator to grant your profile
   "write managed folders" on the filesystem connection, or to create the
   folder for you. Then point at it with `ARCHIMATE_FOLDER_NAME` if it has a
   different name.
2. **The workaround**, if you need to get moving now. Uncomment the two lines
   in the Python tab that set `ARCHIMATE_STORAGE_BACKEND=dataiku_variables`.
   Sessions are then kept in the project's *local variables*, which only needs
   "write project content" — a right any project owner has.

   This was verified end to end on a trial instance: a full 62-element
   interview, 20 generated pages and a 403 KB `.drawio`, with sessions
   surviving a backend restart. The instance accepted a 1 MB variables payload;
   the store caps itself at 2 MB and fails with a readable message rather than
   truncating.

   It is a workaround, not the good option. Project variables are configuration
   rather than data: every save rewrites the whole blob, the sessions are
   readable by anyone who can read the project's variables, and it will not
   scale to many large sessions. Switch back to `dataiku_folder` once the
   folder exists — nothing else changes, the session documents are identical.

The application only calls `upload_stream`, `get_download_stream`,
`list_paths_in_partition` and `delete_path` on the folder. Reference:
[Managed folders](https://doc.dataiku.com/dss/latest/connecting/managed_folders.html)
and the [Python API for managed folders](https://doc.dataiku.com/dss/latest/python-api/managed_folders.html).

## 3. Create the webapp

**Web apps > + New web app > Code web app > Standard.** It has four tabs: HTML,
CSS, JS and Python. Reference:
[Standard web apps](https://doc.dataiku.com/dss/latest/webapps/standard.html).

### What to paste in each tab

| Tab | Paste the entire contents of | Notes |
|---|---|---|
| **HTML** | `frontend/body.html` | A body fragment. No `<html>`, `<head>` or `<body>` tags — DSS supplies those. |
| **CSS** | `frontend/app.css` | All rules are scoped under `#am-app` so they cannot disturb the DSS page. |
| **JS** | `frontend/app.js` | Uses `getWebAppBackendUrl()` when DSS provides it, and plain paths otherwise. |
| **Python** | `dataiku_backend.py` | Three lines of code. It must not create a Flask app and must not call `app.run()`. |

The three front-end files never reference each other by URL, so they paste in
without editing. `tests/test_frontend_contract.py` enforces that.

Do **not** paste `frontend/local_layout.html` anywhere. It is the local-mode
wrapper and DSS never sees it.

### Settings

In the webapp's **Settings**:

- Turn **"Enable a Python backend"** on. Nothing works without it.
- Leave **"Auto-start backend"** on so the backend comes up with the page.
- Leave the code environment on **inherit** unless your project default lacks
  Flask.
- Leave **"Allow API access to backend"** off unless you specifically want to
  call `/api/…` with an API key rather than a browser session.

Then **Start backend** (or save, which restarts it).

### Running English and Dutch side by side

One code base, two webapps. Create a second Standard webapp, paste the same four
tabs into it, and change two lines in its Python tab:

```python
os.environ.setdefault("ARCHIMATE_LOCALE", "nl")
os.environ.setdefault("ARCHIMATE_VARIABLES_KEY", "archimate_sessions_nl")
```

The second variable only matters while you are on the `dataiku_variables`
workaround: two backends are two processes, and they would otherwise do
read-modify-write on the same project-variable blob and lose each other's
sessions. With a managed folder each session is its own file, so both apps can
share one folder and a session started in either language opens in the other.

Both webapps were created this way on the trial instance and both were driven
through a full 62-element interview.

## 4. Check it

Open the webapp. You should see the start screen. To check the backend directly
from a logged-in browser, open:

```
<DSS_URL>/web-apps-backends/<PROJECT_KEY>/<WEBAPP_ID>/api/health
```

The `<WEBAPP_ID>` is the short id in the webapp URL. That path is exactly what
`getWebAppBackendUrl('/api/health')` builds — the front end never hardcodes it.

A healthy response looks like this (this is a real response from the DSS
deployment):

```json
{
  "ok": true,
  "service": "archimate-interviewer",
  "config": {
    "environment": "dataiku",
    "locale": "en",
    "storage_backend": "dataiku_folder",
    "folder_name": "archimate_sessions",
    "storage_root": null,
    "max_elements_per_layer": 40,
    "max_label_chars": 120,
    "max_request_bytes": 1000000,
    "llm_assist_enabled": false,
    "schema_version": "1.0"
  },
  "questions": 62,
  "viewpoints": 17,
  "element_types": 58,
  "legality_pairs": 2058
}
```

`"environment": "dataiku"` confirms `detect_environment()` found the `dataiku`
package inside the backend process, and `"storage_backend": "dataiku_folder"`
confirms `DataikuConfig` was applied.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: No module named 'app'` in the backend log | The package is not in the project library | Redo step 1, check the tree under `lib/python/app/` |
| `Managed folder name not found: archimate_sessions` | The folder does not exist | Step 2 — create it, or switch to the `dataiku_variables` workaround |
| `You may not create a managed folder on connection …` | Connection-level permission, not a project one | Step 2, option 1 or 2 |
| `Could not use the managed folder 'archimate_sessions'` on the first save | The folder does not exist, or the backend cannot write to it | Step 2. The error message names the exact fix. |
| Webapp loads but every request 404s | The Python backend is off | Settings > enable the Python backend, then restart it |
| `HTTP 401 (Not authenticated)` when calling `/api/…` with `curl` | Backend API access is off by design | Use a logged-in browser, or enable "Allow API access to backend" |
| The page renders unstyled | The CSS tab is empty | Paste `frontend/app.css` |
| `RuntimeError: register() has already been called` | The Python tab calls `register` twice | The Python tab should contain only `dataiku_backend.py` |

## Verified on

- Dataiku Cloud trial instance, project `ARCHIMATE_HELPER`, Standard web app
  with a Flask backend running as a Kubernetes-backed webapp process.
- `/api/health` and `/api/questionnaire` returned correctly from the DSS backend
  prefix, with `questions.json` loaded out of the project library.
- Session creation without the managed folder failed with the actionable message
  above rather than a stack trace, which is the intended behaviour.

## What is deliberately not automated

Creating the webapp and pasting the tabs is a manual step. The alternative —
shipping a script that reaches into the DSS API — would be one more thing to keep
in step with the DSS version, for a task that takes two minutes once. If you do
want to script it, note that `POST /public/api/projects/{key}/webapps/` ignores
the `params` in the creation body: create the webapp first, `GET` the definition
back, patch `params.html`, `params.css`, `params.js`, `params.python` and
`params.backendEnabled`, then `PUT` it, then
`PUT .../webapps/{id}/backend/actions/restart`.
