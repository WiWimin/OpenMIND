import json, re, os, pathlib

root = pathlib.Path(r"D:\aaa用户\项目\Ai Web项目\OpenMIND")
be = root / "backend"
app = be / "app"
api = app / "api" / "v1"
out = {}

# router modules
mods = sorted(p.stem for p in api.glob("*.py") if p.name not in ("__init__.py", "router.py"))
out["router_modules"] = mods
out["router_module_count"] = len(mods)

# decorators per module
methods = {}
total = 0
for p in api.glob("*.py"):
    if p.name == "__init__.py":
        continue
    txt = p.read_text(encoding="utf-8", errors="strict")
    found = re.findall(r"@router\.(get|post|patch|put|delete)\b", txt, re.I)
    for m in found:
        methods[m.lower()] = methods.get(m.lower(), 0) + 1
    total += len(found)
out["decorators_api_v1"] = total
out["methods_api_v1"] = methods

# main.py routes
main = (app / "main.py").read_text(encoding="utf-8")
main_routes = re.findall(r"@app\.(get|post|patch|put|delete)\b", main, re.I)
out["main_routes"] = len(main_routes)
out["total_http_endpoints_excl_router_prefixes"] = total + len(main_routes)

# models tables
tables = []
for p in (app / "models").glob("*.py"):
    if p.name == "__init__.py":
        continue
    txt = p.read_text(encoding="utf-8")
    tables += re.findall(r'__tablename__\s*=\s*"([^"]+)"', txt)
out["tables"] = sorted(tables)
out["table_count"] = len(set(tables))

# migrations
vers = sorted((be / "alembic" / "versions").glob("*.py"))
out["migrations"] = [p.name for p in vers]
out["migration_count"] = len(vers)
heads = []
for p in vers:
    txt = p.read_text(encoding="utf-8")
    m = re.search(r'^revision(?::\s*str)?\s*=\s*"([^"]+)"', txt, re.M)
    d = re.search(r'^down_revision(?::[^=]+)?\s*=\s*(.+)$', txt, re.M)
    heads.append((p.name, m.group(1) if m else None, d.group(1).strip() if d else None))
downs = {h[2] for h in heads}
revs = {h[1] for h in heads}
out["migration_heads"] = [r for r in revs if r not in downs]

# services / repositories
svc = [p.name for p in (app / "services").glob("*.py") if p.name != "__init__.py"]
repo = [p.name for p in (app / "repositories").glob("*.py") if p.name != "__init__.py"]
out["services"] = sorted(svc)
out["service_count"] = len(svc)
out["repo_count"] = len(repo)

# api modules count in docs terms
out["route_files"] = sorted(p.name for p in api.glob("*.py"))

# frontend tests
tests = list((root / "frontend" / "tests").rglob("*.ts"))
tvue = list((root / "frontend" / "tests").rglob("*.vue"))
out["frontend_test_files"] = len(tests) + len(tvue)
cases = 0
suite = 0
for p in tests:
    t = p.read_text(encoding="utf-8")
    cases += len(re.findall(r"(?:^|\n)\s*(?:it|test)(?:\.\w+)?\s*\(", t))
    suite += len(re.findall(r"(?:^|\n)\s*describe\s*\(", t))
out["frontend_test_cases_declared"] = cases
out["frontend_describe"] = suite

# e2e specs
e2e = sorted(p.name for p in (root / "frontend" / "e2e").glob("*.spec.ts"))
out["e2e_specs"] = e2e
out["e2e_spec_count"] = len(e2e)

# backend test files / test functions
bt = list((be / "tests").rglob("test_*.py"))
out["backend_test_files"] = len(bt)
bf = 0
for p in bt:
    bf += len(re.findall(r"(?:^|\n)\s*(?:async )?def test_", p.read_text(encoding="utf-8")))
out["backend_test_functions"] = bf

print(json.dumps(out, ensure_ascii=False, indent=2))
