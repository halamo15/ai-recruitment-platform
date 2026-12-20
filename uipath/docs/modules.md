# UiPath Modules (REFramework, Windows - VB.NET)

Principle: **each workflow does one job**. REFramework's `Process.xaml` only *invokes* them in order — no business logic inside it.
Dispatcher and Performer are two separate UiPath projects (same repo), connected by the Orchestrator queue `RecruitmentCandidates`.

```
uipath/
├─ RecruitmentDispatcher/        # Project 1 - fills the queue
└─ RecruitmentPerformer/         # Project 2 - REFramework, consumes the queue
   ├─ Data/Config.xlsx           # Settings / Constants / Assets (already generated)
   └─ Modules/
      ├─ Api/        Api_CheckHealth.xaml, Api_ProcessCandidate.xaml
      ├─ Files/      Files_MoveToFolder.xaml, Files_ValidatePdf.xaml
      ├─ Email/      Email_SendPass.xaml, Email_SendFail.xaml
      ├─ Decision/   Decision_Route.xaml
      └─ Logging/    Log_AppendReviewRow.xaml
```

## 1. Dispatcher (separate project)

| Workflow | Responsibility | In | Out |
|---|---|---|---|
| `Dispatcher_GetMails.xaml` | Read unread mails from HR mailbox | `in_Config` | `out_Mails` |
| `Dispatcher_SaveAttachments.xaml` | Save PDF attachments to `Data\Processing` | `in_Mail`, `in_Folder` | `out_FilePaths` |
| `Files_ValidatePdf.xaml` (shared) | Extension, size > 0, starts with `%PDF` | `in_Path` | `out_IsValid` |
| `Dispatcher_AddToQueue.xaml` | One queue item per CV | `in_FilePath`, `in_CandidateEmail`, `in_Source` | - |

Queue item **SpecificContent**: `FilePath`, `FileName`, `CandidateEmail`, `CandidateName` (optional), `Source`, `ReceivedAt`.
Use `Reference = FileName` so duplicates are visible in Orchestrator.

## 2. Performer - REFramework state mapping

| REFramework state | What it invokes | Notes |
|---|---|---|
| **Init** → `InitAllSettings` | Reads `Config.xlsx`, then overrides `ApiBaseUrl` from Asset `API_Base_URL` | Keep the default template |
| **Init** → custom | `Api_CheckHealth.xaml` | Stop the run if `/health` fails (System Exception) |
| **Get Transaction Data** | Default `GetTransactionData` | `Get Queue Item` from `OrchestratorQueueName` |
| **Process** → `Process.xaml` | 1) `Files_ValidatePdf` 2) `Api_ProcessCandidate` 3) `Decision_Route` | Nothing else lives here |
| **Set Transaction Status** | Default | Success / BusinessRuleException / System Exception |
| **End** | Default + final summary log | |

### Module contracts

**Api_CheckHealth.xaml**
- In: `in_Config` (Dictionary(Of String, Object))
- Out: none; throws `System.Exception` if status != 200

**Api_ProcessCandidate.xaml**
- In: `in_Config`, `in_JobDescriptionPath` (String), `in_CvPath` (String)
- Out: `out_Status` (String: Pass/Fail), `out_MatchScore` (Int32), `out_Summary` (String), `out_TechnicalTask` (String, empty if Fail), `out_CandidateName` (String)
- Behavior: `POST {ApiBaseUrl}{ApiProcessPath}`, multipart: `job_description` (file) + `cvs` (file); timeout `ApiTimeoutSeconds`.
- Errors: 400/422 -> throw `BusinessRuleException` (bad CV, do not retry); 5xx/timeout -> retry `ApiMaxRetries` times with `ApiRetryDelaySeconds`, then throw `System.Exception`.

**Decision_Route.xaml**
- In: `in_Config`, `in_Status`, `in_CandidateEmail`, `in_CandidateName`, `in_TechnicalTask`, `in_FilePath`
- Calls `Email_SendPass` or `Email_SendFail`, then `Files_MoveToFolder` (Archive).

**Email_SendPass.xaml** - In: `in_Config`, `in_To`, `in_CandidateName`, `in_TechnicalTask`. Fills `{{CandidateName}}` / `{{TechnicalTask}}` in `PassTemplate`.
**Email_SendFail.xaml** - In: `in_Config`, `in_To`, `in_CandidateName`. Never include the AI summary / score in the email body.
**Files_MoveToFolder.xaml** - In: `in_SourcePath`, `in_TargetFolder`; Out: `out_NewPath`.
**Log_AppendReviewRow.xaml** - Appends `Timestamp, FileName, Name, Email, Score, Status, Summary` to `ReviewLogPath`.

### Boundaries (do not break)
- No prompts / LLM calls / scoring rules in XAML - that lives in `backend/`.
- No email, file moves, or sheet updates in the backend - that lives here.
- Secrets only in Orchestrator Assets, never in `Config.xlsx` or Git.

## 3. How to wire it in Studio

1. Studio -> Start -> **Robotic Enterprise Framework** -> name `RecruitmentPerformer`, language **VB.NET**, Windows. Save into `uipath/RecruitmentPerformer` (replace the generated `Data\Config.xlsx` with ours).
2. Create each module above as an empty workflow under `Modules\<Group>\` with the exact argument names/types from the contracts.
3. Open `Framework\Process.xaml` -> add three **Invoke Workflow File** activities (`Files_ValidatePdf`, `Api_ProcessCandidate`, `Decision_Route`), passing `in_Config` and the queue item values (`in_TransactionItem.SpecificContent("FilePath").ToString`).
4. In `Framework\InitAllApplications.xaml` invoke `Api_CheckHealth`.
5. Run against `uvicorn app.main:app` with `EVALUATION_MODE=MOCK`, then add the Dispatcher project.

### Calling the API (HTTP Request activity)
- Method POST, URL `in_Config("ApiBaseUrl").ToString + in_Config("ApiProcessPath").ToString`
- Body type: **Multipart/form-data**; parts: `job_description` = file path of the JD, `cvs` = file path of the CV.
- Parse the response with *Deserialize JSON*: `results(0)("status")`, `("match_score")`, `("summary")`, `("technical_task")`.
