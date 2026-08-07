# ---------------------------------------------------------------------------
# Paste the contents of this file into the PYTHON tab of the Dataiku
# Standard code webapp. Nothing else goes in that tab.
#
# Before it will work:
#   1. Enable the Python backend in the webapp settings.
#   2. Put the `app/` package where DSS can import it. Either copy it into the
#      project library under lib/python/, or add its parent folder to
#      pythonPath in the project's external-libraries.json.
#      See docs/dataiku-install.md for both routes, with screenshots of where
#      each setting lives.
#   3. Create a managed folder named `archimate_sessions` in the project flow
#      and give the webapp write access to it.
#
# DSS has already created the Flask object called `app`. This file must never
# create one, and must never call app.run().
# ---------------------------------------------------------------------------

from app.config import DataikuConfig
from app.registration import register

register(app, DataikuConfig())  # noqa: F821 - `app` is provided by DSS
