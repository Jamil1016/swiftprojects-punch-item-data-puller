import requests
import os
from dotenv import load_dotenv  # (unused in this file—OK to keep or remove)
from urllib.parse import urlencode
import pandas as pd
from datetime import datetime
import sys
import re

from credentials import get_token, get_user_id
from check_ui import checkui, select_one
from dictionary import unique_var  # (unused here)

# ----------------------------
# Paths / constants
# ----------------------------
def app_base_dir():
    """Return the folder of the .exe when frozen, else the folder of this .py file."""
    if getattr(sys, "frozen", False):  # running as a PyInstaller exe
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

base_url = "https://prod.api.swiftprojects.io"
script_dir = app_base_dir()
output_file = os.path.join(script_dir, "output_pending_requirements.xlsx")


# ----------------------------
# Small helper: print HTTP debug info
# ----------------------------
def print_http_debug(resp, note=""):
    """Print status, content-type, and the first part of the body (helps when API isn't JSON)."""
    try:
        ctype = resp.headers.get("Content-Type")
    except Exception:
        ctype = None
    body_preview = ""
    try:
        body_preview = resp.text[:400]
    except Exception:
        pass
    print(
        f"❌ {datetime.now():%Y-%m-%d %H:%M:%S} | {note} | "
        f"Status={getattr(resp, 'status_code', 'NA')} {getattr(resp, 'reason', '')} | "
        f"Content-Type={ctype}"
    )
    if body_preview:
        print(f"   Body (first 400): {body_preview}")


# ----------------------------
# GET with up to 3 retries
# ----------------------------
def get_with_retries(url, headers, params=None, note="GET", return_json=True):
    """
    Do a GET request with up to 3 tries.
    - Prints the reason when an error happens.
    - Returns:
        * dict/list if JSON expected and OK
        * requests.Response if return_json=False
        * None after 3 failures (so caller can 'pass')
    """
    for attempt in range(1, 4):
        try:
            r = requests.get(url, headers=headers, params=params, timeout=60)
            r.raise_for_status()

            if not return_json:
                return r

            # Expecting JSON
            if "application/json" not in (r.headers.get("Content-Type") or "").lower():
                print_http_debug(r, f"{note} non-JSON response")
                raise ValueError("Expected JSON response.")

            data = r.json()
            return data

        except Exception as e:
            # If HTTPError, print server body; else print the Python exception
            if isinstance(e, requests.HTTPError) and hasattr(e, "response") and e.response is not None:
                print_http_debug(e.response, f"{note} failed (attempt {attempt}/3)")
            else:
                print(f"❌ {datetime.now():%Y-%m-%d %H:%M:%S} | {note} failed (attempt {attempt}/3): {e}")

            if attempt == 3:
                print(f"⚠️ {datetime.now():%Y-%m-%d %H:%M:%S} | {note} giving up after 3 attempts. Passing.")
                return None


# ----------------------------
# API helpers
# ----------------------------
def get_organizations(token, user_id):
    """Return org list for the user; [] if request fails."""
    url = f"{base_url}/api/users/{user_id}/organizations?page=0&pageSize=500"
    headers = {"Authorization": f"Bearer {token}"}
    data = get_with_retries(url, headers, note="Fetch organizations")
    if not isinstance(data, dict):
        return []
    return data.get("list", [])


def get_pending_items(token, org_name_ref):
    """
    Return list of pending items for the selected org; [] if request fails.
    Keeps your urlencode(safe="%") approach.
    """
    headers = {"Authorization": f"Bearer {token}"}
    params = {
        "filter": f"PUNCH%20ITEMS%20{org_name_ref}",
        "filterOptions": '{"status":{"approved":false}}',
        "timezone": "America/New_York",  # leave as-is
        "dateFormat": "yyyy-MM-dd'T'HH:mm:ssZ",
    }
    safe_unique = urlencode(params, safe="%")
    url_items = f"{base_url}/api/next/user-priorities/_report?{safe_unique}"
    data = get_with_retries(url_items, headers, note="Fetch pending items")
    if not isinstance(data, dict):
        return []
    return data.get("list", [])


# ----------------------------
# Main
# ----------------------------
def main():
    """
    1) Get token & user
    2) Let user pick org
    3) Fetch pending items for that org
    4) Let user pick projects
    5) For each item, fetch requirements and build output rows
    6) Return DataFrame
    """
    token = get_token()
    user_id = get_user_id(token)
    headers = {"Authorization": f"Bearer {token}"}

    # 1) Pick an organization (single-select UI)
    list_organization = get_organizations(token, user_id)
    unique_organization = sorted({org.get("name") for org in list_organization if org.get("name")})
    if not unique_organization:
        print("⚠️ No organizations found for this user.")
        return pd.DataFrame()

    selected_org = select_one(unique_organization, "Select Organization")
    if not selected_org:
        print("⚠️ No organization selected. Exiting.")
        return pd.DataFrame()

    print(f"✅ {datetime.now():%Y-%m-%d %H:%M:%S} | Selected Organization: {selected_org}")

    # 2) Encode special characters in the organization name for URL
    org_name_ref = re.sub(r"[!@#$%\^&\*\(\)\+=\[\]\{\}\|;:'\",<>/\?`~ ]", "%20", selected_org)
    org_name_ref = re.sub(r"(?:%20)+", "%20", org_name_ref).strip("%20")

    # 3) Fetch pending items
    list_pending_items = get_pending_items(token, org_name_ref)
    if not list_pending_items:
        print("⚠️ No pending items returned by API.")
        return pd.DataFrame()
    
    pd.DataFrame(list_pending_items).to_excel("debug_pending_items.xlsx", index=False)  # Output list of pending requirements for debugging.

    # 4) Let user pick projects (multi-select UI)
    list_projects = sorted({item.get("Project") for item in list_pending_items if item.get("Project")})
    if not list_projects:
        print("⚠️ No projects found in pending items.")
        return pd.DataFrame()

    selected_projects = checkui(list_projects)  # returns list of selected projects
    if not selected_projects:
        print("⚠️ No projects selected. Exiting.")
        return pd.DataFrame()

    print(f"✅ {datetime.now():%Y-%m-%d %H:%M:%S} | Selected Projects:")
    for proj in selected_projects:
        print(f"   - {proj}")

    # 5) Filter items: only selected projects + Assigned To not None + only pending and in progress
    status_options = {"in_progress", "pending"}  # set for faster checking
    filtered_items = [
        item
        for item in list_pending_items
        if (
            item.get("Project") in selected_projects
            and item.get("Assigned To") is not None
            and item.get("Status") in status_options
            and item.get("Requirement Status") in status_options
        )
    ]

    if not filtered_items:
        print("⚠️ No items matched your filters (project/assignee/status).")
        return pd.DataFrame()

    # Progress checkpoints (0%, 10%, ..., 100%)
    checkpoints = [i / 10 for i in range(11)]
    data_task_list = []
    item_count = 0
    item_count_total = len(filtered_items)

    print(
        """
          Reminder:
            - The data retrieved are:
              • Items with status 'in_progress' or 'pending'
              • 'Assigned To' is not None
              • Only from the projects you selected
        """
    )

    # 6) For each item, fetch its requirements and record rows
    for item in filtered_items:
        task_did = item.get("Task DID")
        if not task_did:
            continue

        url_task = f"{base_url}/api/asset-tasks/{task_did}/requirements"
        cUrl = f"https://swiftprojects.io/#/app/assets/tasks/{task_did}/requirements"

        # 3-try fetch per task; skip if it keeps failing
        data = get_with_retries(url_task, headers)
        json_data = data.get("list", []) if isinstance(data, dict) else []

        for req in json_data:
            data_task_list.append(
                {
                    "Organization": item.get("Organization"),
                    "Project": item.get("Project"),
                    "Asset Id": item.get("Asset Id"),
                    "Asset Name": item.get("Asset Name"),
                    "Assigned To": item.get("Assigned To"),
                    "Status": item.get("Status"),
                    "Requirement": req.get("name"),
                    "Requirement Status": req.get("status"),
                    "Requirement Description": req.get("description"),
                    "Task Name": item.get("Task Name"),
                    "URL": cUrl,
                }
            )

        # Progress tracking
        item_count += 1
        if item_count_total:
            progress = item_count / item_count_total
            for cp in checkpoints[:]:  # iterate over a copy so we can remove safely
                if progress >= cp:
                    print(
                        f"⏳ {datetime.now():%Y-%m-%d %H:%M:%S} | "
                        f"Progress: {cp*100:.0f}% ({item_count}/{item_count_total})"
                    )
                    checkpoints.remove(cp)

    print(
        f"✅ {datetime.now():%Y-%m-%d %H:%M:%S} | Data retrieval complete. | "
        f"{len(data_task_list)} tasks processed."
    )
    
    data_task_list = pd.DataFrame(data_task_list)
    data_task_list = data_task_list[data_task_list["Organization"] == selected_org]  # just in case
    return data_task_list


# ----------------------------
# Entrypoint
# ----------------------------
if __name__ == "__main__":
    df = main()

    # Save only if there is data (prevents making an empty file silently)
    if not df.empty:
        try:
            df.to_excel(output_file, index=False, engine="openpyxl", sheet_name="report")
            print(f"✅ {datetime.now():%Y-%m-%d %H:%M:%S} | Data saved to {output_file}.")
        except Exception as e:
            print(f"❌ {datetime.now():%Y-%m-%d %H:%M:%S} | Failed to save Excel: {e}")
    else:
        print("ℹ️ No data to save.")

    input("Press Enter to exit...")

