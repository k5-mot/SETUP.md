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

# 1. 既定のノートブック保存先（ローカル）にノートブックとセクションを開く（なければ作成する）
$NotebookFolder = ''
$OneNote.GetSpecialLocation(2, [ref]$NotebookFolder)   # slDefaultNotebookFolder
$NotebookId = ''
$OneNote.OpenHierarchy((Join-Path $NotebookFolder $NotebookName), '', [ref]$NotebookId, 1)   # cftNotebook
$SectionId = ''
$OneNote.OpenHierarchy("$SectionName.one", $NotebookId, [ref]$SectionId, 3)   # cftSection

# 2. 前回作成したページを削除し、手順書ごとに1ページを作成
$Xml = ''
$OneNote.GetHierarchy($SectionId, 4, [ref]$Xml)   # hsPages
Select-Xml -Content $Xml -XPath '//one:Page' -Namespace $Ns | ForEach-Object { $OneNote.DeleteHierarchy($_.Node.ID) }
foreach ($Page in (Get-Content -LiteralPath (Join-Path $PageDir 'manifest.json') -Raw -Encoding UTF8 | ConvertFrom-Json)) {
    $PageId = ''
    $OneNote.CreateNewPage($SectionId, [ref]$PageId, 0)
    $OneNote.UpdatePageContent((Get-Content -LiteralPath $Page.file -Raw -Encoding UTF8).Replace('__PAGE_ID__', $PageId))
}

# 3. セクションをディスクに保存し、セクションファイルを出力先へコピーする
#    COMのPublish（pfOneNote）は環境によってOneNoteごと異常終了するため使わない。
#    ローカルのノートブックでは、セクションファイル自体がOneNote形式の.oneである。
$Xml = ''
$OneNote.GetHierarchy($SectionId, 0, [ref]$Xml)   # hsSelf
$SectionFile = (Select-Xml -Content $Xml -XPath '//one:Section' -Namespace $Ns).Node.path
$SyncStart = (Get-Date).AddSeconds(-2)   # ファイル時刻の丸めを考慮する
$OneNote.SyncHierarchy($SectionId)
# ページを作り直したため、保存されるとセクションファイルの更新日時が新しくなる
$Deadline = (Get-Date).AddSeconds(30)
while (-not ((Test-Path -LiteralPath $SectionFile) -and
        (Get-Item -LiteralPath $SectionFile).LastWriteTime -ge $SyncStart)) {
    if ((Get-Date) -gt $Deadline) { throw "セクションファイルが保存されない: $SectionFile" }
    Start-Sleep -Milliseconds 500
}
Copy-Item -LiteralPath $SectionFile -Destination $OutputFile -Force
