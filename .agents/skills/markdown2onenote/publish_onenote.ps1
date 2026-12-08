# main.py が作成したページXMLをOneNoteへ登録し、セクションファイルを書き出す。
# OneNoteのCOMを使うため、Windows PowerShell 5.1で実行する。
param(
    [Parameter(Mandatory)][string]$PageDir,
    [Parameter(Mandatory)][string]$NotebookName,
    [Parameter(Mandatory)][string]$SectionName,
    [Parameter(Mandatory)][string]$OutputFile
)
$ErrorActionPreference = "Stop"
$OneNote = New-Object -ComObject OneNote.Application
$Ns = @{ one = 'http://schemas.microsoft.com/office/onenote/2013/onenote' }

# 開いた直後のセクションは読み込みが終わるまでhrNotYetSynchronizedになるため、読み込みを待って再試行する
function Invoke-WhenLoaded([scriptblock]$Action) {
    $Deadline = (Get-Date).AddSeconds(60)
    while ($true) {
        try {
            return & $Action
        } catch {
            $Code = $_.Exception.InnerException.HResult
            if ($Code -ne 0x8004201D -or (Get-Date) -gt $Deadline) { throw }   # hrNotYetSynchronized
            Start-Sleep -Milliseconds 500
        }
    }
}

function Get-Hierarchy([string]$Id, [int]$Scope) {
    Invoke-WhenLoaded {
        $Xml = ''
        $OneNote.GetHierarchy($Id, $Scope, [ref]$Xml)
        $Xml
    }
}

# 1. 既定のノートブック保存先（ローカル）にノートブックを開く（なければ作成する）
$NotebookFolder = ''
$OneNote.GetSpecialLocation(2, [ref]$NotebookFolder)   # slDefaultNotebookFolder
$NotebookId = ''
$OneNote.OpenHierarchy((Join-Path $NotebookFolder $NotebookName), '', [ref]$NotebookId, 1)   # cftNotebook

# 2. 前回作成したセクションを完全に削除して作り直す
#    ページだけを削除すると、削除したページの履歴がセクションファイルに残り、変換のたびに大きくなる。
#    開いた直後のノートブックはセクションの一覧が空で返るため、一覧からは探さずにセクションを開いて削除する。
$SectionId = ''
$OneNote.OpenHierarchy("$SectionName.one", $NotebookId, [ref]$SectionId, 3)   # cftSection
Invoke-WhenLoaded { $OneNote.DeleteHierarchy($SectionId, [DateTime]::MinValue, $true) }   # deletePermanently
$SectionId = ''
$OneNote.OpenHierarchy("$SectionName.one", $NotebookId, [ref]$SectionId, 3)   # cftSection

# 3. 手順書ごとに1ページを作成
foreach ($Page in (Get-Content -LiteralPath (Join-Path $PageDir 'manifest.json') -Raw -Encoding UTF8 | ConvertFrom-Json)) {
    $PageId = ''
    $OneNote.CreateNewPage($SectionId, [ref]$PageId, 0)
    $OneNote.UpdatePageContent((Get-Content -LiteralPath $Page.file -Raw -Encoding UTF8).Replace('__PAGE_ID__', $PageId))
}

# 4. セクションをディスクに保存し、セクションファイルを出力先へコピーする
#    COMのPublish（pfOneNote）は環境によってOneNoteごと異常終了するため使わない。
#    ローカルのノートブックでは、セクションファイル自体がOneNote形式の.oneである。
$Xml = Get-Hierarchy $SectionId 0   # hsSelf
$SectionFile = (Select-Xml -Content $Xml -XPath '//one:Section' -Namespace $Ns).Node.path
$SyncStart = (Get-Date).AddSeconds(-2)   # ファイル時刻の丸めを考慮する
$OneNote.SyncHierarchy($SectionId)
# 保存は数回に分かれて書き込まれるため、作り直した後の更新が2秒間止まるまで待つ
$Deadline = (Get-Date).AddSeconds(60)
$Last = $null
$StableSince = $null
while ($true) {
    if ((Get-Date) -gt $Deadline) { throw "セクションファイルが保存されない: $SectionFile" }
    Start-Sleep -Milliseconds 500
    if (-not (Test-Path -LiteralPath $SectionFile)) { continue }
    $Item = Get-Item -LiteralPath $SectionFile
    if ($Item.LastWriteTime -lt $SyncStart) { continue }
    $Current = "$($Item.LastWriteTime.Ticks)/$($Item.Length)"
    if ($Current -ne $Last) {
        $Last = $Current
        $StableSince = Get-Date
    } elseif (((Get-Date) - $StableSince).TotalSeconds -ge 2) {
        break
    }
}
Copy-Item -LiteralPath $SectionFile -Destination $OutputFile -Force
