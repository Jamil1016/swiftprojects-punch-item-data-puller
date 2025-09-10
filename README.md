# SwiftProjects Pending Requirements Scraper

This project is a Python automation tool that connects to the **SwiftProjects.io API**, retrieves all **pending punch items** for a selected organization and project(s), and saves the results into an Excel file.

It uses a **Tkinter UI** for selection, has retry logic for API requests, and can be packaged as an `.exe` for easy use.

---

## 📂 Project Structure

```
TSC_Swift_Req_Scraper/
│
├── main.py                # Main script (fetch data, filter, build Excel)
├── check_ui.py            # Tkinter UI components (multi-select and single-select)
├── credentials.py         # Login and user ID extraction from JWT
├── dictionary.py          # Dictionary of special characters → URL-encoded replacements
├── output_pending_requirements.xlsx  # (generated) final Excel output
└── README.md              # Documentation (this file)
```

---

## ⚙️ Requirements

- **Python 3.11+**
- The following libraries:
  ```bash
  pip install requests pandas python-dotenv pwinput pyjwt openpyxl
  ```

---

## ▶️ Usage

### 1. Run the Script
```bash
python main.py
```

When packaged as `.exe`:
```bash
PunchItems_Swift_Req_Scraper.exe
```

### 2. Authentication
- Enter your **SwiftProjects.io email and password** (these are not saved).
- If correct, the script retrieves a valid JWT token.

### 3. Organization Selection
- The script fetches the list of organizations your account has access to.
- A **searchable Tkinter UI** lets you select exactly one organization.

### 4. Project Selection
- The script then retrieves all **pending items** for that organization.
- You get a **multi-select UI** with a search box to choose projects.

### 5. Filtering
The script automatically filters:
- Only items with status: **`in_progress`** or **`pending`**
- Items where **Assigned To is not None**
- Only items from your selected projects

### 6. Progress
During processing you’ll see checkpoints:
```
⏳ 2025-09-10 14:33:12 | Progress: 50% (25/50)
```

### 7. Output
Results are saved to Excel:
```
output_pending_requirements.xlsx
```

---

## 📜 Script Details

### `main.py`
- **Handles workflow:**
  1. Get token (`credentials.py`)
  2. Select organization (`check_ui.select_one`)
  3. Get pending items (`get_pending_items`)
  4. Select projects (`check_ui.checkui`)
  5. For each item, fetch **requirements** from `/asset-tasks/.../requirements`
  6. Save to Excel

- **Key features:**
  - Retry logic for failed API requests (`_get_with_retries`)
  - Progress bar (10% increments)
  - DataFrame built with columns:  
    `Organization, Project, Asset Id, Asset Name, Assigned To, Status, Requirement, Requirement Status, Requirement Description, Task Name, URL`

---

### `check_ui.py`
- Provides **Tkinter windows** for selection:
  - `checkui(choices)` → multi-select with search + scroll  
  - `select_one(choices, title)` → single-select with search + scroll
- Both return the selected values (list or string).

---

### `credentials.py`
- Handles **login** to SwiftProjects API:
  - Prompts for email & password (hidden input with `pwinput`)
  - Calls `POST /api/auth/token`
  - Returns an **idToken**
- Decodes JWT using **PyJWT** to get the `sub` (user ID).

---

### `dictionary.py`
- A dictionary (`unique_var`) mapping special characters to their **URL-encoded equivalents**.
- Example:
  ```python
  unique_var = {
      "/": "%2F",
      " ": "%20",
      "&": "%26",
      "#": "%23",
      ...
  }
  ```
- Helps in cleaning org/project names for safe API calls.

---

## 🛠️ Improvements & Notes

- **Retries**: All API requests retry up to 3 times before skipping.
- **Debugging**: If API returns non-JSON, first 400 chars of the response are printed.
- **Excel output**: Uses `openpyxl` for `.xlsx`.
- **JWT decoding**: No signature verification (safe here since we only need `sub` claim).
- **Exe build**: You can build a standalone exe with PyInstaller:
  ```bash
  pyinstaller --onefile --name PunchItems_Swift_Req_Scraper main.py
  ```

---

## 🚀 Example Run

```
Please enter your login credentials. (swiftprojects.io management account)
Enter your email: user@example.com
Enter your password: ********
✅ 2025-09-10 14:31:05 | Token obtained successfully.
✅ 2025-09-10 14:31:06 | Selected Organization: Ericsson/AT&T/KS
✅ 2025-09-10 14:31:08 | Selected Projects:
   - Ericsson/AT&T/KS
⏳ 2025-09-10 14:32:00 | Progress: 50% (25/50)
✅ 2025-09-10 14:33:12 | Data retrieval complete. | 50 tasks processed.
✅ 2025-09-10 14:33:13 | Data saved to output_pending_requirements.xlsx
```

---

## 📌 Tips
- If you get `AttributeError: module 'jwt' has no attribute 'decode'` → uninstall `jwt` and install `PyJWT`.
- If you want to distribute to teammates, package into `.exe` and provide usage instructions.
- Keep `dictionary.py` updated if new special chars appear in org/project names.
