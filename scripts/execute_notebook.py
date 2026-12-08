"""Execute the report notebook in the project environment and record cell evidence."""
import json
import os
from pathlib import Path
import sys

from jupyter_client import KernelManager
from jupyter_client.kernelspec import KernelSpecManager
import nbformat
from nbclient import NotebookClient

root=Path(__file__).resolve().parents[1]
runtime=root/".audit-runs/jupyter"
for variable,name in {"IPYTHONDIR":"ipython","JUPYTER_CONFIG_DIR":"config",
                      "JUPYTER_DATA_DIR":"data","JUPYTER_RUNTIME_DIR":"runtime"}.items():
    directory=runtime/name
    directory.mkdir(parents=True,exist_ok=True)
    os.environ[variable]=str(directory)
kernels=runtime/"kernels"
spec=kernels/"week2"
spec.mkdir(parents=True,exist_ok=True)
(spec/"kernel.json").write_text(json.dumps({"argv":[sys.executable,"-m","ipykernel_launcher","-f","{connection_file}"],
                                           "display_name":"Week 2","language":"python"}),encoding="utf-8")
manager=KernelManager(kernel_name="week2",kernel_spec_manager=KernelSpecManager(
    kernel_dirs=[str(kernels)],ensure_native_kernel=False))
path=root/"notebooks/Week_2_Logistics_EDA.ipynb"
notebook=nbformat.read(path,as_version=4)
NotebookClient(notebook,km=manager,timeout=180,resources={"metadata":{"path":str(root)}}).execute()
count=sum(cell.cell_type=="code" for cell in notebook.cells)
assert all(cell.execution_count is not None for cell in notebook.cells if cell.cell_type=="code")
nbformat.write(notebook,path)
(root/"outputs/metrics/notebook_execution.json").write_text(json.dumps({"code_cells":count,"errors":0}),encoding="utf-8")
print(f"Executed {count} notebook code cells.")
