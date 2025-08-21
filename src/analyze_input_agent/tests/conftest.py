import os
import sys


def _add_src_to_path():
    this_dir = os.path.dirname(__file__)
    project_root = os.path.abspath(os.path.join(this_dir, "..", "..", ".."))
    src_dir = os.path.join(project_root, "src")
    for p in (project_root, src_dir):
        if p not in sys.path:
            sys.path.insert(0, p)


_add_src_to_path()


