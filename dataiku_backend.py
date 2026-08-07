# ---------------------------------------------------------------------------
# Paste the contents of this file into the PYTHON tab of the Dataiku
# Standard code webapp. Nothing else goes in that tab.
#
# Before it will work:
#   1. Enable the Python backend in the webapp settings.
#   2. Put the `app/` package where DSS can import it. Either copy it into the
#      project library under lib/python/, or add its parent folder to
#      pythonPath in the project's external-libraries.json.
#   3. Create a managed folder named `archimate_sessions` in the project flow
#      and give the webapp write access to it.
#
# If step 3 is refused with "You may not create a managed folder on connection
# ...", your DSS profile lacks the connection-level right to create one. Ask an
# administrator to grant it -- a managed folder is the right store. To get
# moving without waiting, uncomment the two lines below: sessions are then kept
# in the project's local variables instead, which only needs "write project
# content". Read the trade-offs in app/storage/dataiku_variables_store.py first;
# it does not scale to many large sessions.
#
#   import os
#   os.environ.setdefault("ARCHIMATE_STORAGE_BACKEND", "dataiku_variables")
#
# DSS has already created the Flask object called `app`. This file must never
# create one, and must never call app.run().
# ---------------------------------------------------------------------------

from app.config import DataikuConfig
from app.registration import register

register(app, DataikuConfig())  # noqa: F821 - `app` is provided by DSS
