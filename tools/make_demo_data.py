"""Fill data/cases.json with a realistic mix of live cases so every screen has something to show.

Run:  python tools/make_demo_data.py          (adds data only if the database has no cases; GHS_DB picks the file)
Used for screenshots, the pitch deck and the demo video. All text is synthetic; no personal data.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import os  # noqa: E402

from ghs.cases import Assessment, CaseService, LabResult, Role, SqliteCaseRepository  # noqa: E402

service = CaseService(SqliteCaseRepository(os.environ.get("GHS_DB") or ROOT / "data" / "ghs.db"))   # GHS_DB picks the database file
if service.cases():
    print("cases already exist, nothing added")
    raise SystemExit

service.seed_samples()
ids = [c.case_id for c in sorted(service.cases(), key=lambda c: c.case_id)]
A = Assessment
# 1 Kisoro: all the way to the regional centre and into response
service.perform(ids[0], Role.CALL_DESK, "desk_verify", "Caller confirms bleeding and one death.", A(5, 4, 4))
service.perform(ids[0], Role.DISTRICT, "district_verify", "Team found four sick people in two households.", A(5, 4, 4))
service.perform(ids[0], Role.LAB, "lab_result", "", lab=LabResult.POSITIVE)
service.perform(ids[0], Role.DISTRICT, "escalate", "Needs regional support and isolation ward.")
service.perform(ids[0], Role.PHEOC, "start_response", "Rapid response team deployed.")
# 2 Mbarara: district verified, waiting for district action
service.perform(ids[1], Role.CALL_DESK, "desk_verify", "Funeral gathering linked cases.", A(4, 4, 3))
service.perform(ids[1], Role.DISTRICT, "district_verify", "Water source suspected.", A(4, 4, 3))
# 3 Mbale: desk verified only
service.perform(ids[2], Role.CALL_DESK, "desk_verify", "Several unexplained deaths, one village.", A(4, 3, 3))
# 4 Gulu: dismissed by the call desk is not wanted; leave in the inbox
# 5 Hoima: desk verified then closed after quick response
service.perform(ids[4], Role.CALL_DESK, "desk_verify", "Animal deaths and skin sores reported.", A(3, 2, 3))
service.perform(ids[4], Role.DISTRICT, "district_verify", "Vets and health team confirmed.", A(3, 2, 3))
service.perform(ids[4], Role.DISTRICT, "start_response", "Carcass burial and community advice.")
service.perform(ids[4], Role.DISTRICT, "close", "Response completed, no new cases.")
print("demo cases added:", len(service.cases()))
