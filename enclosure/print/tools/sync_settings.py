"""Copy the final Metadata/project_settings.config of a sliced 3MF into its project 3MF.

    python3 tools/sync_settings.py X_SLICED.3mf X.3mf

The project 3MF is assembled from the CLI's first pass (supports OFF, so auto-arrange works),
so its embedded settings still said enable_support = 0. Bambu Studio compares those embedded
values with the installed preset of the same name and shows the process preset as modified
('*'), i.e. the GUI would slice WITHOUT supports unless somebody notices. After this step the
project carries exactly the settings the G-code was sliced with, and the GUI opens it clean.
"""
import shutil
import sys
import zipfile

sliced, project = sys.argv[1], sys.argv[2]
settings = zipfile.ZipFile(sliced).read("Metadata/project_settings.config")
tmp = project + ".tmp"
with zipfile.ZipFile(project) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
    for info in zin.infolist():
        data = settings if info.filename == "Metadata/project_settings.config" else zin.read(info.filename)
        zout.writestr(info, data)
shutil.move(tmp, project)
print("synced settings %s -> %s (%d bytes)" % (sliced, project, len(settings)))
