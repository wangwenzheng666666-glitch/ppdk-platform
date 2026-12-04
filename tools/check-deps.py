import importlib

mods = ["click", "uvicorn", "fastapi", "pydantic", "pytest", "httpx", "anyio"]
for name in mods:
    try:
        mod = importlib.import_module(name)
        version = getattr(mod, "__version__", "")
        print(f"  {name:10s} OK   {version}")
    except Exception as exc:  # noqa: BLE001
        print(f"  {name:10s} MISSING: {exc}")
