"""Local entry point. This file exists only for local mode.

    python run_local.py     then open http://127.0.0.1:5000

Everything it does beyond calling register() is serving the front end, which in
Dataiku is DSS's job rather than Flask's.
"""

import os
import sys

from flask import Flask, Response, abort

from app.config import LocalConfig
from app.registration import register

HERE = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(HERE, "frontend")

# The three files that map one to one onto the Dataiku webapp tabs. None of them
# references the others; only the local wrapper below knows they exist together.
TAB_FILES = {
    "body.html": "text/html; charset=utf-8",
    "app.css": "text/css; charset=utf-8",
    "app.js": "application/javascript; charset=utf-8",
}


def _read(name):
    path = os.path.join(FRONTEND_DIR, name)
    if not os.path.exists(path):
        raise RuntimeError("front-end file missing: %s" % path)
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


def create_app(config=None):
    app = Flask(__name__)
    register(app, config or LocalConfig())

    @app.route("/")
    def index():
        # The wrapper is the only place that knows the fragment and the two
        # asset files belong together, which is what keeps the three tab files
        # paste-able into Dataiku without editing.
        page = _read("local_layout.html")
        placeholder = "{{BODY}}"
        if page.count(placeholder) != 1:
            raise RuntimeError(
                "local_layout.html must contain the body placeholder exactly once, "
                "found %d. A second copy (in a comment, for instance) would be "
                "substituted too." % page.count(placeholder)
            )
        return Response(page.replace(placeholder, _read("body.html")), mimetype="text/html")

    @app.route("/frontend/<path:name>")
    def frontend_asset(name):
        mimetype = TAB_FILES.get(name)
        if mimetype is None:
            abort(404)
        return Response(_read(name), mimetype=mimetype)

    return app


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    port = int(os.environ.get("PORT", "5000"))
    host = os.environ.get("HOST", "127.0.0.1")
    debug = "--no-debug" not in argv

    app = create_app()
    config = app.extensions["archimate"].config
    print("ArchiMate Viewpoint Interviewer")
    print("  environment:      %s" % config.environment)
    print("  storage backend:  %s" % config.storage_backend)
    print("  sessions in:      %s" % os.path.abspath(config.storage_root))
    print("  open:             http://%s:%d" % (host, port))
    app.run(host=host, port=port, debug=debug)


if __name__ == "__main__":
    main()
