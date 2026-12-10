"""Week 7: every case in the access_test_cases sheet, as one parametrised test.

The cases are read from tests/data/access_test_cases.csv, an export of the
access_test_cases sheet in datasets/week07/week07_users_and_roles.xlsx. The
workbook is never committed (its users sheet holds the training passwords),
but this sheet has no secrets, so its CSV copy is, and the test runs anywhere.
"""

import csv
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

import pandas as pd
import pytest

from app.config import REPO_ROOT

CASES_CSV = Path(__file__).parent / "data" / "access_test_cases.csv"
USERS_XLSX = REPO_ROOT / "datasets" / "week07" / "week07_users_and_roles.xlsx"

with CASES_CSV.open(newline="", encoding="utf-8") as cases_file:
    CASES = list(csv.DictReader(cases_file))


def sheet_password(username: str) -> str:
    """The user's starting password, from the local users sheet."""
    if not USERS_XLSX.exists():
        pytest.skip(f"{USERS_XLSX.name} not found (it is never committed)")
    users = pd.read_excel(USERS_XLSX, sheet_name="users")
    return str(users.set_index("username").loc[username, "temp_password"])


def send(client, auth_headers, case: dict[str, str]):
    """Make the case's request as its user.

    "GET /sales/summary?region=West" is sent with that user's token;
    "POST /auth/login (with temp_password)" logs in with their password.
    """
    method, target = case["request"].split(" ", 1)
    if method == "POST":
        path = target.split()[0]
        password = sheet_password(case["username"])
        return client.post(
            path, json={"username": case["username"], "password": password}
        )
    url = urlsplit(target)
    return client.get(
        url.path,
        params=parse_qsl(url.query),  # also turns Modern%20Trade into Modern Trade
        headers=auth_headers(case["username"]),
    )


@pytest.mark.parametrize("case", CASES, ids=[case["case_id"] for case in CASES])
def test_access_case(anon_client, auth_headers, case):
    response = send(anon_client, auth_headers, case)

    expected_status = int(case["expected_status"])
    assert (
        response.status_code == expected_status
    ), f"{case['case_id']} ({case['tests']}): {response.text}"
    body = response.json()
    if expected_status == 200:
        assert body["row_count"] == int(case["expected_row_count"])
        assert body["net_value"] == pytest.approx(
            float(case["expected_net_value"]), abs=0.005
        )
    else:
        # Refused with the one error shape, and no data.
        assert set(body) == {"error"}


def test_there_are_15_cases():
    assert [case["case_id"] for case in CASES] == [f"A{n:02}" for n in range(1, 16)]


def test_csv_matches_the_sheet():
    """The committed CSV is still an exact copy of the sheet."""
    if not USERS_XLSX.exists():
        pytest.skip(f"{USERS_XLSX.name} not found (it is never committed)")
    sheet = pd.read_excel(USERS_XLSX, sheet_name="access_test_cases")
    pd.testing.assert_frame_equal(pd.read_csv(CASES_CSV), sheet, check_dtype=False)
