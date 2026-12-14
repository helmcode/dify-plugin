# Import dify_plugin first, as main.py does: it patches networking (gevent)
# before requests is loaded.
import dify_plugin  # noqa: F401
